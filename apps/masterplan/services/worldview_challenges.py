"""Later positions that push against earlier ones (WORLDVIEW_AND_KNOWLEDGE_SPEC §4.2, phase D).

The reader (phase B) already extends a position a new piece restates. This is the other half: when a position argued
later challenges one argued earlier, the person is asked whether they changed their mind. Nothing changes until they
answer (`worldview.decide_challenge`).

- **Positions are compared, not pieces.** Every piece was read before this existed, so a check at reading time would
  never see a change already in the catalogue. A position is due when it has never been compared or has gained
  evidence since; the whole catalogue is therefore worked through once, `BATCH` a tick, and a new piece after that.
- **Only a later one challenges an earlier one**, by the date each was last argued, and a pair is asked about once.
- **Proposed positions are compared too**, and the question waits until the earlier one is held: a position the person
  confirms next month is then already compared.
- **A pair found is checked before it is asked.** The comparison sees sentences; lifted out of its piece, a line on being
  found in AI search read as one on fact-checking, and the owner was asked about it (2027-01-02). So each pair is read
  again with the text around its quotes, and is a question only when both answer the same one and cannot both stand.
  A pair that fails is kept as `unrelated`, so it is not paid for twice.
- **The person's key pays** (the reader's `_complete`, FR-59).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func

from apps.masterplan.services import worldview
from apps.masterplan.services import worldview_reader as reader
from apps.masterplan.worldview import Position, PositionChallenge, PositionEvidence

#: Positions compared in one model call, each against every earlier one.
BATCH = 40
MAX_WHY = 240
#: What a position must be to challenge or be challenged: one the person skipped, denied or gave up is settled.
LIVE = ("held", "proposed")

# Judged on the owner's 155 live positions, 2027-01-01. Asked for contradictions ("could not sincerely hold both"), it
# returned none, not even "a tool, not a crutch" against "a collaboration partner, not a tool"; asked what the author
# would no longer write unchanged, six to eight.
_SYSTEM = """You compare one author's POSITIONS, each a sentence they argued in their published writing, with the date they
last argued it. Find where a position marked NEW CHALLENGES an EARLIER one: the author, holding the later sentence,
would probably not write the earlier one unchanged today.

It is a challenge when the later one:
- denies what the earlier one asserts, or asserts what it denies ("AI is a calculator, nothing more" and, later,
  "AI is a colleague, not a calculator"), or
- reverses its advice, its cause or its priority ("ship first, test later" and, later, "nothing ships untested").

It is NOT a challenge when the later one:
- repeats, sharpens, extends or gives an example of the earlier one,
- adds something the earlier one leaves open, so that both stand as written,
- is about another subject that shares its words.

Each one is put to the author as a question: "Did you change your mind, or do you hold both?" So return the pairs worth
asking about, where that is a real question, and none where the answer is obviously "both". Most batches have none to
three. If one later position challenges several earlier ones that say the same thing, return the closest one only.

Answer with JSON only: {"challenges": [{"new": "P12", "earlier": "P3", "why": "one plain sentence, at most 200
characters, addressed to the author as you: what the later one says that the earlier one does not allow. Never use the
P numbers in it."}]}"""


#: The pieces shown for each side of a pair, the latest first, and how much of each around its quote.
CHECK_PIECES = 3
CHECK_CONTEXT = 700

# Judged 2027-01-02, three times each, on the 13 pairs the comparison had found in the owner's catalogue (none a real
# change of mind: asked about 0 of 39) and on four invented reversals (11 of 12). Showing the comparison itself the pieces
# and quotes did not help: it still paired different subjects.
_CHECK = """One author's two POSITIONS, an EARLIER and a LATER one, were picked out because the later one may show they changed their
mind. Each comes with the pieces it was argued in and the text around it. Decide whether to ask the author about them.

First say, from the surrounding text and not from the sentence alone, what QUESTION each one answers: what it is about, in
which situation, for whom. Put it as broadly as the author argues it: a general claim made in a piece about one tool or one
project is still general, and two pieces with different occasions can answer the same question. A sentence lifted out of
its piece can sound like it is about something else, or be a figure of speech. Two that share words ("ship", "trust",
"tool") often answer different questions: "Speed wins", on releasing software, and "Speed kills", on hiring people.

Ask only when BOTH hold:
- they answer the SAME question, and
- as meant in their pieces, the author could not keep the earlier one as it stands while holding the later one. If one only
  adds a condition, a limit, a case or a next step that the other leaves room for, there is nothing to ask. Take each
  with the limits its own text puts on it.

When in doubt, do not ask: a question about two things the author never set against each other wastes their time.

Answer with JSON only: {"earlier_about": "...", "later_about": "...", "same_question": true or false, "ask": true or false,
"why": "one plain sentence, at most 200 characters, addressed to the author as you: what the later one says that the earlier
one does not allow"}"""


def _shown(db, user_id: Any, label: str, position_id: Any) -> str:
    """One side of a pair: the sentence, its date, and the text around it in the pieces that argue it."""
    row = worldview._owned(db, user_id, position_id)
    evidence = worldview._view(db, row)["evidence"][-CHECK_PIECES:][::-1]
    worldview._with_context(db, user_id, [{"evidence": evidence}], chars=CHECK_CONTEXT)
    return f"{label} ({row.last_developed}): {row.statement}" + "".join(
        f"\nfrom \"{e['piece_title'] or 'untitled'}\":\n{e['context'] or e['quote']}" for e in evidence)


def check_pair(db, user_id: Any, earlier_id: Any, later_id: Any) -> str | None:
    """Why to ask the person about this pair, or None when there is nothing to ask. One model call. An answer that is not
    the JSON asked for raises."""
    shown = f"{_shown(db, user_id, 'EARLIER', earlier_id)}\n\n{_shown(db, user_id, 'LATER', later_id)}"
    text, _spent = reader._complete([{"role": "system", "content": _CHECK}, {"role": "user", "content": shown}],
                                    user_id=user_id, db=db, purpose="worldview_challenge_check")
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    data = json.loads(match.group(0) if match else text)
    if not isinstance(data, dict) or not isinstance(data.get("ask"), bool):
        raise ValueError("the check answered without saying whether to ask")
    why = " ".join(str(data.get("why") or "").split())[:MAX_WHY]
    return why if data["ask"] and data.get("same_question") is True and why else None


def due(db, user_id: Any) -> list[Any]:
    """The ids of positions to compare, oldest first: never compared, or with evidence newer than the comparison."""
    newest = (db.query(PositionEvidence.position_id.label("pid"), func.max(PositionEvidence.created_at).label("at"))
              .group_by(PositionEvidence.position_id).subquery())
    rows = (db.query(Position.id).outerjoin(newest, newest.c.pid == Position.id)
            .filter(Position.user_id == worldview._uid(user_id), Position.status.in_(LIVE),
                    Position.last_developed.isnot(None),
                    (Position.challenges_checked_at.is_(None)) | (newest.c.at > Position.challenges_checked_at))
            .order_by(Position.last_developed, Position.created_at, Position.id).all())
    return [pid for (pid,) in rows]


def _parse(text: str, count: int) -> list[tuple[int, int, str]]:
    """(later, earlier, why) as list indexes. An answer that is not the JSON asked for raises: the batch stays due."""
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    data = json.loads(match.group(0) if match else text)
    items = data.get("challenges") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("the comparison answered without a list of challenges")
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        pair = [re.fullmatch(r"P(\d+)", str(item.get(k) or "").strip().upper()) for k in ("new", "earlier")]
        why = " ".join(str(item.get("why") or "").split())
        if not all(pair) or not why:
            continue
        later, earlier = (int(m.group(1)) - 1 for m in pair)
        if 0 <= later < count and 0 <= earlier < count:
            out.append((later, earlier, why[:MAX_WHY]))
    return out


def find_challenges(db, user_id: Any, limit: int = BATCH) -> dict[str, int]:
    """Compare up to `limit` due positions with every earlier one and record the questions. Commits. No model call when
    nothing is due or nothing is earlier."""
    started = datetime.now(timezone.utc)
    batch = set(due(db, user_id)[: max(0, limit)])
    if not batch:
        return {"compared": 0, "added": 0}
    rows = [(r.id, r.statement, r.last_developed) for r in
            db.query(Position).filter(Position.user_id == worldview._uid(user_id), Position.status.in_(LIVE),
                                      Position.last_developed.isnot(None))
            .order_by(Position.last_developed, Position.created_at, Position.id).all()]
    new = [i for i, row in enumerate(rows) if row[0] in batch]
    found: list[tuple[int, int, str]] = []
    if any(rows[i][2] > rows[0][2] for i in new):
        listed = "\n".join(f"P{i} ({day}): {text}" for i, (_, text, day) in enumerate(rows, start=1))
        text, _spent = reader._complete(
            [{"role": "system", "content": _SYSTEM},
             {"role": "user", "content": f"POSITIONS, oldest first\n{listed}\n\n"
                                         f"NEW: {', '.join(f'P{i + 1}' for i in new)}"}],
            user_id=user_id, db=db, purpose="worldview_challenges")
        found = _parse(text, len(rows))
    asked = {frozenset(pair) for pair in
             db.query(PositionChallenge.earlier_id, PositionChallenge.later_id)
             .filter(PositionChallenge.user_id == worldview._uid(user_id)).all()}
    checked = []
    for later, earlier, why in found:
        pair = frozenset((rows[later][0], rows[earlier][0]))
        if rows[later][0] not in batch or rows[later][2] <= rows[earlier][2] or pair in asked:
            continue  # not one it was asked about, not later, or asked already (either way round)
        asked.add(pair)
        # Recorded after the last check: each call commits, and a failed one must leave the whole batch due.
        checked.append((rows[earlier][0], rows[later][0], why, check_pair(db, user_id, rows[earlier][0], rows[later][0])))
    for earlier_id, later_id, found_why, ask_why in checked:
        db.add(PositionChallenge(user_id=worldview._uid(user_id), earlier_id=earlier_id, later_id=later_id,
                                 why=ask_why or found_why, status="open" if ask_why else "unrelated"))
    # `started`, not now: evidence that arrived during the call is newer, so its position is due again.
    (db.query(Position).filter(Position.id.in_(batch))
     .update({Position.challenges_checked_at: started}, synchronize_session=False))
    db.commit()
    return {"compared": len(batch), "added": sum(1 for c in checked if c[3])}
