"""Release handoff, phase 1 — `RELEASE_HANDOFF_SPEC.md`.

The proof the spec asks for before a real release: the finished 2.27.0 run (38025672838), replayed from its
recorded GitHub responses minute by minute, walks `running → at_gate → approved → published → done` from
its own job times, names the approver, computes the 10 min 34 s gate wait, and writes the task and the
note. Then the ways it stops: a failed job, a cancelled run, a rejected gate, no run, a stall. And the
properties: the same tick twice changes nothing, each stage notifies once, a handoff is the caller's.
"""
from __future__ import annotations

import copy
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi import HTTPException

from apps.automation.release_handoff import ReleaseHandoff
from apps.automation.services import release_handoff_service as rh

pytestmark = pytest.mark.app_profile

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "release_handoff"
RUN = json.loads((FIXTURES / "run_2_27_0.json").read_text())["workflow_runs"][0]
JOBS = json.loads((FIXTURES / "jobs_2_27_0.json").read_text())["jobs"]
APPROVALS = json.loads((FIXTURES / "approvals_2_27_0.json").read_text())
REPO = "Masterplanner25/aindy-runtime"
USER = uuid.uuid4()


def at(clock: str) -> datetime:
    return datetime.fromisoformat(f"2026-10-10T{clock}+00:00")


def _ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


class FakeGitHub:
    """GitHub as it stood at one moment of the 2.27.0 run, rebuilt from the recorded responses."""

    def __init__(self, moment: datetime, *, jobs=None, run=None, approvals=None, tagged=True):
        self.moment, self.calls = moment, []
        self._jobs, self._run, self._approvals, self._tagged = jobs, run, approvals, tagged

    def tag_exists(self, repo, tag):
        self.calls.append("tag_exists")
        return self._tagged

    def _pypi(self):
        return next(j for j in JOBS if j["name"] == "Publish to PyPI")

    def _testpypi(self):
        return next(j for j in JOBS if j["name"] == "Publish to TestPyPI")

    def _waiting(self) -> bool:
        return _ts(self._testpypi()["completed_at"]) <= self.moment < _ts(self._pypi()["started_at"])

    def find_run(self, repo, tag):
        self.calls.append("find_run")
        if self._run is not None:
            return self._run
        return self.get_run(repo, RUN["id"]) if self.moment >= _ts(RUN["created_at"]) else None

    def get_run(self, repo, run_id):
        self.calls.append("get_run")
        if self._run is not None:
            return self._run
        run = dict(RUN)
        if self.moment < _ts(RUN["updated_at"]):
            run.update(status="in_progress", conclusion=None)
        return run

    def jobs(self, repo, run_id):
        self.calls.append("jobs")
        if self._jobs is not None:
            return self._jobs
        out = []
        for job in JOBS:
            job = dict(job)
            started, completed = _ts(job["started_at"]), _ts(job["completed_at"])
            if job["name"] == "Publish to PyPI" and self._waiting():
                job.update(status="waiting", conclusion=None, completed_at=None)
            elif self.moment < started:
                job.update(status="queued", conclusion=None, started_at=None, completed_at=None)
            elif self.moment < completed:
                job.update(status="in_progress", conclusion=None, completed_at=None)
            out.append(job)
        return out

    def pending_deployments(self, repo, run_id):
        self.calls.append("pending_deployments")
        if self._jobs is not None:  # a hand-built failure: no gate is open
            return []
        return [{"environment": {"id": 15804342446, "name": "production"}}] if self._waiting() else []

    def approvals(self, repo, run_id):
        self.calls.append("approvals")
        if self._approvals is not None:
            return self._approvals
        return APPROVALS if self.moment >= _ts(self._pypi()["started_at"]) else []


@pytest.fixture
def records(monkeypatch):
    """The owners' syscalls and the email channel, recorded instead of performed."""
    calls = {"syscalls": [], "mail": []}

    def dispatch(db, user_id, name, payload, capability):
        calls["syscalls"].append((name, payload, capability))
        if name == "sys.v1.task.create":
            return {"task_id": str(len(calls["syscalls"])), "task_name": payload["name"]}
        if name == "sys.v1.memory.write":
            return {"node": {"id": "node-1"}}
        return {}

    def send(**kwargs):
        calls["mail"].append(kwargs)
        return {"success": True, "route": "smtp", "error": None}

    monkeypatch.setattr(rh, "_dispatch", dispatch)
    monkeypatch.setattr(rh, "_recipient", lambda db, handoff: "owner@example.com")
    monkeypatch.setenv("AINDY_GITHUB_TOKEN", "github_pat_test")
    monkeypatch.delenv("AINDY_RELEASE_REPOS", raising=False)
    calls["send"] = send
    return calls


def _handoff(db_session, tag="v2.27.0", *, created="04:54:00"):
    data = rh.start_handoff(db_session, USER, REPO, tag)
    row = db_session.query(ReleaseHandoff).filter(ReleaseHandoff.id == data["id"]).one()
    row.created_at = row.stage_at = at(created)
    db_session.commit()
    return row


def _tick(db_session, row, clock, records, **github):
    return rh.process(db_session, row, FakeGitHub(at(clock), **github), now=at(clock), send=records["send"])


def _syscalls(records, name):
    return [payload for n, payload, _ in records["syscalls"] if n == name]


# ── The proof: 2.27.0, replayed ─────────────────────────────────────────────────────────────


def test_the_finished_run_reads_as_every_stage_with_its_approver_and_gate_wait():
    seen = rh.observe(RUN, JOBS, [], APPROVALS)
    assert [stage for stage, _, _ in seen["events"]] == ["running", "at_gate", "approved", "published", "done"]
    assert seen["approved_by"] == "Masterplanner25"
    assert seen["gate_wait_seconds"] == 10 * 60 + 34
    assert seen["failure"] is None


def test_the_2_27_0_run_replayed_minute_by_minute(db_session, records):
    row = _handoff(db_session)
    assert row.stage == "requested" and row.task_name == "Release aindy-runtime 2.27.0"
    assert [n for n, _, _ in records["syscalls"]] == ["sys.v1.task.create", "sys.v1.task.start"]

    assert _tick(db_session, row, "04:54:10", records) == []           # tag pushed, run not created yet
    assert _tick(db_session, row, "04:55:00", records) == ["running"]
    assert row.run_id == "38025672838" and row.run_url.endswith("/38025672838")
    assert _tick(db_session, row, "04:56:10", records) == []           # TestPyPI still publishing

    assert _tick(db_session, row, "04:57:00", records) == ["at_gate"]
    [gate_mail] = records["mail"]
    assert gate_mail["subject"] == "aindy-runtime 2.27.0 is waiting for your approval"
    assert "https://github.com/Masterplanner25/aindy-runtime/actions/runs/38025672838" in gate_mail["body"]
    assert "2 min 5 s after the run started" in gate_mail["body"]

    for clock in ("04:58:00", "05:03:00", "05:06:59"):                 # waiting for the owner: nothing moves
        assert _tick(db_session, row, clock, records) == []
    assert len(records["mail"]) == 1

    assert _tick(db_session, row, "05:07:10", records) == ["approved"]
    assert row.approved_by == "Masterplanner25"
    assert rh.serialize(row)["gate_wait_seconds"] == 634
    assert _tick(db_session, row, "05:07:30", records) == ["published"]
    assert _tick(db_session, row, "05:08:35", records) == []           # wheel verified, release not yet
    assert _tick(db_session, row, "05:09:00", records) == ["done"]

    # `tagged`: the tag's first sight (04:54:10), which starts the no-run limit; it is not a stage.
    assert [h["stage"] for h in row.history] == [
        "requested", "tagged", "running", "at_gate", "approved", "published", "done"]
    assert row.history[3]["at"] == "2026-10-10T04:56:26+00:00"        # the gate from TestPyPI's own end time
    assert _syscalls(records, "sys.v1.task.complete_full") == [{"task_name": "Release aindy-runtime 2.27.0"}]
    [note] = _syscalls(records, "sys.v1.memory.write")
    assert note["node_type"] == "outcome" and "release:2.27.0" in note["tags"]
    assert "Approved by Masterplanner25 after waiting 10 min 34 s at the gate." in note["content"]
    assert "docs/upgrades/APP_HANDOFF_v2.27.0.md" in note["content"]
    assert "Handoff to done: 14 min 39 s." in note["content"]
    assert _syscalls(records, "sys.v1.task.create")[-1]["name"] == "Adopt aindy-runtime 2.27.0 in A.I.N.D.Y."
    assert row.memory_node_id == "node-1" and row.adoption_task_id
    assert [m["subject"] for m in records["mail"]] == ["aindy-runtime 2.27.0 is waiting for your approval",
                                                       "aindy-runtime 2.27.0 is published"]
    assert set(row.notified) == {"at_gate", "done"}


def test_a_run_handed_off_after_the_gate_is_followed_without_asking_for_approval(db_session, records):
    row = _handoff(db_session, created="05:07:15")
    assert _tick(db_session, row, "05:07:20", records) == ["running", "at_gate", "approved"]
    assert records["mail"] == []                                       # nothing left to ask of the owner
    assert _tick(db_session, row, "05:10:00", records) == ["published", "done"]
    assert [m["subject"] for m in records["mail"]] == ["aindy-runtime 2.27.0 is published"]


def test_a_run_finished_before_its_handoff_has_no_handoff_to_done_time(db_session, records):
    # Found live 2026-10-15: handing off the finished 2.27.0 run wrote "Handoff to done: -120 h 42 min".
    row = _handoff(db_session, created="06:00:00")
    assert _tick(db_session, row, "06:00:30", records)[-1] == "done"
    [note] = _syscalls(records, "sys.v1.memory.write")
    assert "Handoff to done" not in note["content"]


# ── Restart safety and notifications ───────────────────────────────────────────────────────


def test_the_same_tick_twice_changes_nothing(db_session, records):
    row = _handoff(db_session)
    _tick(db_session, row, "04:57:00", records)
    before = (row.stage, copy.deepcopy(row.history), copy.deepcopy(row.notified), len(records["syscalls"]))
    assert _tick(db_session, row, "04:57:00", records) == []
    assert (row.stage, row.history, row.notified, len(records["syscalls"])) == before
    assert len(records["mail"]) == 1


def test_a_terminal_handoff_is_never_read_again(db_session, records):
    row = _handoff(db_session)
    _tick(db_session, row, "05:09:00", records)
    github = FakeGitHub(at("05:10:00"))
    assert rh.process(db_session, row, github, now=at("05:10:00"), send=records["send"]) == []
    assert github.calls == []


def test_a_failed_send_is_recorded_and_not_retried(db_session, records):
    row = _handoff(db_session)
    failing = lambda **kwargs: {"success": False, "route": "smtp", "error": "auth failed"}  # noqa: E731
    rh.process(db_session, row, FakeGitHub(at("04:57:00")), now=at("04:57:00"), send=failing)
    assert row.notified["at_gate"]["success"] is False and row.notified["at_gate"]["error"] == "auth failed"
    assert rh.notify(db_session, row, "at_gate", send=records["send"]) is None
    assert records["mail"] == []


# ── The ways a release stops ───────────────────────────────────────────────────────────────


def _failed_smoke_jobs():
    jobs = [dict(j) for j in JOBS[:5]]
    jobs[4].update(conclusion="failure", html_url="https://github.com/x/job/5")
    return jobs


def test_a_failed_job_stops_the_handoff_names_the_job_and_leaves_the_task_open(db_session, records):
    row = _handoff(db_session)
    run = {**RUN, "status": "completed", "conclusion": "failure"}
    assert _tick(db_session, row, "04:57:00", records, jobs=_failed_smoke_jobs(), run=run) == ["running", "failed"]
    assert row.failure == {"reason": "job_failed", "job": "Install Smoke Test", "conclusion": "failure",
                           "url": "https://github.com/x/job/5"}
    [mail] = records["mail"]
    assert mail["subject"] == "aindy-runtime 2.27.0 release stopped: Install Smoke Test ended failure"
    assert _syscalls(records, "sys.v1.task.complete_full") == []
    assert _syscalls(records, "sys.v1.memory.write") == []


def test_a_cancelled_run_stops_the_handoff(db_session, records):
    row = _handoff(db_session)
    run = {**RUN, "status": "completed", "conclusion": "cancelled"}
    jobs = [{**j, "conclusion": "cancelled"} if j["name"] == "Publish to PyPI" else j for j in JOBS[:7]]
    _tick(db_session, row, "05:00:00", records, jobs=jobs, run=run)
    assert row.stage == "failed" and row.failure["reason"] == "cancelled"


def test_a_rejected_gate_stops_the_handoff(db_session, records):
    row = _handoff(db_session)
    rejected = [{**APPROVALS[0], "state": "rejected"}]
    run = {**RUN, "status": "completed", "conclusion": "failure"}
    jobs = [{**j, "conclusion": "failure", "started_at": None} if j["name"] == "Publish to PyPI" else j
            for j in JOBS[:7]]
    assert _tick(db_session, row, "05:00:00", records, jobs=jobs, run=run, approvals=rejected) == [
        "running", "at_gate", "failed"]
    assert row.failure["reason"] == "rejected" and row.failure["by"] == "Masterplanner25"
    assert "rejected by Masterplanner25" in records["mail"][-1]["subject"]


def _no_run(github: FakeGitHub) -> FakeGitHub:
    github.find_run = lambda repo, tag: None
    return github


def test_no_run_within_the_limit_of_the_tag_fails_as_no_run(db_session, records):
    row = _handoff(db_session, created="04:00:00")
    github = _no_run(FakeGitHub(at("04:00:00")))
    assert rh.process(db_session, row, github, now=at("04:01:00"), send=records["send"]) == []  # tag seen
    assert rh.process(db_session, row, github, now=at("04:31:00"), send=records["send"]) == []
    assert rh.process(db_session, row, github, now=at("04:32:00"), send=records["send"]) == ["failed"]
    assert row.failure["reason"] == "no_run"
    assert "no publish run was found" in records["mail"][-1]["subject"]


def test_a_handoff_requested_before_its_tag_waits_for_the_tag(db_session, records):
    """2.29.0, 2026-10-30: requested 03:11, tag pushed 03:47, run at 03:47. It failed at 03:41 as
    `no_run`, because the limit counted from the request (`RELEASE-NO-RUN-FROM-REQUEST-1`)."""
    row = _handoff(db_session, created="03:11:00")
    untagged = _no_run(FakeGitHub(at("03:11:00"), tagged=False))
    for clock in ("03:12:00", "03:41:30", "03:46:00"):
        assert rh.process(db_session, row, untagged, now=at(clock), send=records["send"]) == []
    tagged = _no_run(FakeGitHub(at("03:47:00")))
    assert rh.process(db_session, row, tagged, now=at("03:47:10"), send=records["send"]) == []
    assert row.stage == "requested" and row.failure is None
    assert [e["stage"] for e in row.history] == ["requested", "tagged"]
    assert records["mail"] == []


def test_a_tag_that_never_comes_fails_as_no_tag_after_the_stall_limit(db_session, records, monkeypatch):
    monkeypatch.setenv("AINDY_RELEASE_STALL_MINUTES", "60")
    row = _handoff(db_session, created="04:00:00")
    untagged = _no_run(FakeGitHub(at("04:00:00"), tagged=False))
    assert rh.process(db_session, row, untagged, now=at("04:59:00"), send=records["send"]) == []
    assert rh.process(db_session, row, untagged, now=at("05:01:00"), send=records["send"]) == ["failed"]
    assert row.failure["reason"] == "no_tag"
    assert "the tag was never pushed" in records["mail"][-1]["subject"]


def test_no_stage_change_for_the_limit_fails_as_stalled(db_session, records, monkeypatch):
    monkeypatch.setenv("AINDY_RELEASE_STALL_MINUTES", "60")
    row = _handoff(db_session)
    _tick(db_session, row, "04:57:00", records)                       # at the gate since 04:56:26
    assert _tick(db_session, row, "05:06:00", records) == []
    github = FakeGitHub(at("05:00:00"))                                 # GitHub still says: waiting
    assert rh.process(db_session, row, github, now=at("05:57:00"), send=records["send"]) == ["failed"]
    assert row.failure["reason"] == "stalled" and row.failure["stage"] == "at_gate"


# ── The handoff itself ─────────────────────────────────────────────────────────────────────


def test_a_handoff_is_refused_for_another_repo_a_bad_tag_a_duplicate_or_no_token(db_session, records, monkeypatch):
    for repo, tag in (("someone/else", "v1.0.0"), (REPO, "2.27.0"), (REPO, "latest")):
        with pytest.raises(HTTPException) as refused:
            rh.start_handoff(db_session, USER, repo, tag)
        assert refused.value.status_code == 422
    _handoff(db_session)
    with pytest.raises(HTTPException) as duplicate:
        rh.start_handoff(db_session, USER, REPO, "v2.27.0")
    assert duplicate.value.status_code == 409
    monkeypatch.delenv("AINDY_GITHUB_TOKEN")
    with pytest.raises(HTTPException) as no_token:
        rh.start_handoff(db_session, USER, REPO, "v2.28.0")
    assert no_token.value.status_code == 503


def test_handoffs_are_the_callers_own(db_session, records):
    _handoff(db_session)
    assert [h["tag"] for h in rh.list_handoffs(db_session, USER)["handoffs"]] == ["v2.27.0"]
    assert rh.list_handoffs(db_session, uuid.uuid4())["handoffs"] == []


def test_a_tag_handed_off_again_after_a_failure_reuses_its_open_task(db_session, records):
    first = _handoff(db_session)
    _tick(db_session, first, "04:57:00", records, jobs=_failed_smoke_jobs(),
          run={**RUN, "status": "completed", "conclusion": "failure"})
    second = rh.start_handoff(db_session, USER, REPO, "v2.27.0")
    assert len(_syscalls(records, "sys.v1.task.create")) == 1
    assert second["task_id"] == first.task_id and second["task_name"] == first.task_name
    assert [h["stage"] for h in rh.list_handoffs(db_session, USER, active_only=True)["handoffs"]] == ["requested"]


def test_a_released_tag_cannot_be_handed_off_again(db_session, records):
    # Found live 2026-10-15: a second handoff of the released 2.27.0 wrote a second adoption task.
    row = _handoff(db_session)
    _tick(db_session, row, "05:09:00", records)
    with pytest.raises(HTTPException) as again:
        rh.start_handoff(db_session, USER, REPO, "v2.27.0")
    assert again.value.status_code == 409 and "already released" in again.value.detail["message"]


def test_route_names_fit_the_event_source_column():
    for name in ("automation.release.handoff", "automation.release.list", "automation.release.approve",
                 "automation.release.reject"):
        assert len(name) <= 32


def test_the_watcher_is_idle_without_open_handoffs(monkeypatch):
    class Session:
        def query(self, *_):
            return self

        def filter(self, *_):
            return self

        def order_by(self, *_):
            return self

        def all(self):
            return []

        def close(self):
            pass

    monkeypatch.setattr("AINDY.db.database.SessionLocal", Session)
    assert rh.release_handoff_watch() == {"handoffs": 0, "moved": 0, "skipped": False}


def test_gate_wait_is_read_from_history_not_wall_clock():
    row = ReleaseHandoff(history=[{"stage": "at_gate", "at": "2026-10-10T04:56:26+00:00"},
                                 {"stage": "approved", "at": "2026-10-10T05:07:00+00:00"}])
    assert rh.gate_wait_seconds(row) == 634
    assert rh._duration(634) == "10 min 34 s" and rh._duration(timedelta(hours=2).total_seconds()) == "2 h 0 min"


# ── Phase 3a: approve or reject from A.I.N.D.Y. (§7.3) ────────────────────────────────────


class ReviewingGitHub(FakeGitHub):
    """The 2.27.0 run at its gate, recording the decisions sent instead of sending them."""

    def __init__(self, moment, **kwargs):
        super().__init__(moment, **kwargs)
        self.reviews = []

    def review(self, repo, run_id, environment_ids, state, comment):
        self.reviews.append({"repo": repo, "run_id": run_id, "environment_ids": environment_ids,
                             "state": state, "comment": comment})
        return []


@pytest.fixture
def approve_token(monkeypatch):
    monkeypatch.setenv("AINDY_GITHUB_APPROVE_TOKEN", "github_pat_approve_test")


def _at_gate(db_session, records):
    row = _handoff(db_session)
    _tick(db_session, row, "04:57:00", records)
    assert row.stage == "at_gate"
    return row


def test_approve_sends_one_review_for_production_as_the_owner(db_session, records, approve_token):
    row = _at_gate(db_session, records)
    github = ReviewingGitHub(at("05:00:00"))
    data = rh.decide(db_session, USER, row.id, "approved", comment="ship it", github=github)
    assert github.reviews == [{"repo": REPO, "run_id": str(RUN["id"]), "environment_ids": [15804342446],
                               "state": "approved", "comment": "Approved from A.I.N.D.Y. (collaborator): ship it"}]
    assert data["decision"]["state"] == "approved" and data["decision"]["via"] == "collaborator"
    assert data["can_decide"] is False
    # The stage is GitHub's to move: still at the gate until the next tick reads the approval.
    assert data["stage"] == "at_gate"


def test_reject_sends_rejected_and_the_next_tick_stops_the_handoff(db_session, records, approve_token):
    row = _at_gate(db_session, records)
    github = ReviewingGitHub(at("05:00:00"))
    rh.decide(db_session, USER, row.id, "rejected", github=github)
    assert github.reviews[0]["state"] == "rejected"
    assert github.reviews[0]["comment"] == "Rejected from A.I.N.D.Y. (collaborator)"
    run = {**RUN, "status": "completed", "conclusion": "failure"}
    jobs = [{**j, "conclusion": "failure", "started_at": None} if j["name"] == "Publish to PyPI" else j
            for j in JOBS[:7]]
    _tick(db_session, row, "05:01:00", records, jobs=jobs, run=run, approvals=[{**APPROVALS[0], "state": "rejected"}])
    assert row.stage == "failed" and row.failure["reason"] == "rejected"


def test_a_gate_already_decided_on_github_is_409_and_sends_nothing(db_session, records, approve_token):
    row = _at_gate(db_session, records)
    github = ReviewingGitHub(at("05:08:00"))          # PyPI started 05:07: production no longer pending
    with pytest.raises(HTTPException) as refused:
        rh.decide(db_session, USER, row.id, "approved", github=github)
    assert refused.value.status_code == 409 and "already decided" in refused.value.detail["message"]
    assert github.reviews == []


def test_a_second_decision_is_409_and_sends_nothing(db_session, records, approve_token):
    row = _at_gate(db_session, records)
    rh.decide(db_session, USER, row.id, "approved", github=ReviewingGitHub(at("05:00:00")))
    again = ReviewingGitHub(at("05:00:05"))
    with pytest.raises(HTTPException) as refused:
        rh.decide(db_session, USER, row.id, "approved", github=again)
    assert refused.value.status_code == 409 and again.reviews == []


def test_nothing_is_decided_without_the_approve_token(db_session, records, monkeypatch):
    monkeypatch.delenv("AINDY_GITHUB_APPROVE_TOKEN", raising=False)
    row = _at_gate(db_session, records)
    assert rh.serialize(row)["can_decide"] is False
    github = ReviewingGitHub(at("05:00:00"))
    with pytest.raises(HTTPException) as refused:
        rh.decide(db_session, USER, row.id, "approved", github=github)
    assert refused.value.status_code == 503 and github.reviews == []
    assert "Collaborator card" not in records["mail"][-1]["body"]


def test_the_gate_email_mentions_the_card_only_with_the_token(db_session, records, approve_token):
    _at_gate(db_session, records)
    assert "Collaborator card" in records["mail"][-1]["body"]


def test_another_users_handoff_is_404(db_session, records, approve_token):
    row = _at_gate(db_session, records)
    github = ReviewingGitHub(at("05:00:00"))
    with pytest.raises(HTTPException) as refused:
        rh.decide(db_session, uuid.uuid4(), row.id, "approved", github=github)
    assert refused.value.status_code == 404 and github.reviews == []


def test_a_handoff_not_at_the_gate_is_409(db_session, records, approve_token):
    row = _handoff(db_session)
    _tick(db_session, row, "04:55:00", records)       # running
    with pytest.raises(HTTPException) as refused:
        rh.decide(db_session, USER, row.id, "approved", github=ReviewingGitHub(at("04:55:00")))
    assert refused.value.status_code == 409
    with pytest.raises(HTTPException) as bad:
        rh.decide(db_session, USER, row.id, "maybe")
    assert bad.value.status_code == 422


def test_an_approval_from_the_card_is_in_the_outcome_note(db_session, records, approve_token):
    row = _at_gate(db_session, records)
    rh.decide(db_session, USER, row.id, "approved", github=ReviewingGitHub(at("05:00:00")))
    _tick(db_session, row, "05:09:00", records)
    assert row.stage == "done"
    note = _syscalls(records, "sys.v1.memory.write")[0]["content"]
    assert "Approved by Masterplanner25 after waiting 10 min 34 s at the gate, approved from A.I.N.D.Y. by the " \
           "Collaborator card." in note


def test_the_review_call_posts_once_with_the_approve_token_only(monkeypatch):
    from apps.automation.services import github_actions as gh

    monkeypatch.setenv("AINDY_GITHUB_TOKEN", "read-token")
    monkeypatch.setenv("AINDY_GITHUB_APPROVE_TOKEN", "approve-token")
    monkeypatch.setattr("AINDY.platform_layer.external_call_service.perform_external_call",
                        lambda **kw: kw["operation"]())
    sent = []

    class Response:
        status_code = 200

        def json(self):
            return [{"id": 1}]

    class Http:
        def post(self, url, json, headers, timeout):
            sent.append((url, json, headers["Authorization"]))
            return Response()

    gh.GitHubActions(session=Http()).review(REPO, "38025672838", [15804342446], "approved", "Approved from A.I.N.D.Y.")
    assert sent == [(f"https://api.github.com/repos/{REPO}/actions/runs/38025672838/pending_deployments",
                     {"environment_ids": [15804342446], "state": "approved", "comment": "Approved from A.I.N.D.Y."},
                     "Bearer approve-token")]
    monkeypatch.delenv("AINDY_GITHUB_APPROVE_TOKEN")
    with pytest.raises(gh.GitHubUnavailable):
        gh.GitHubActions(session=Http()).review(REPO, "1", [1], "approved", "x")
    assert len(sent) == 1


def test_stage_events_are_written_in_their_own_transaction(monkeypatch):
    """A stage event follows a commit, so the stage is already final: runtime 2.49.0 (DEC-158) would
    otherwise let a request's later failure roll back `start_handoff`'s `release.requested` event."""
    calls = []
    monkeypatch.setattr("AINDY.core.system_event_service.emit_system_event", lambda **kw: calls.append(kw))
    handoff = ReleaseHandoff(id="h1", user_id=uuid.uuid4(), repo="o/r", tag="v1.2.3", version="1.2.3",
                             stage="requested")
    rh._emit(object(), handoff, "requested")
    assert calls and calls[0]["independent"] is True
    assert calls[0]["event_type"] == "release.requested"
