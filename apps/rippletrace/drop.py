from sqlalchemy import JSON, Column, String, DateTime, Text, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from AINDY.db.database import Base


class DropPointDB(Base):
    __tablename__ = "drop_points"
    id = Column(String, primary_key=True, index=True)
    title = Column(String)
    platform = Column(String)
    url = Column(String, nullable=True)
    date_dropped = Column(DateTime)
    # What the piece is about: from its stored text when it has some (`services/piece_themes.py`, WORK_MODEL_SPEC
    # §11.2), otherwise from the feed's tags or summary at ingest. The engines read this.
    core_themes = Column(Text)
    # The tags the publisher's feed carried, as the author typed them: declared, kept apart from what the text says.
    declared_themes = Column(Text, nullable=True)
    # `text` when core_themes came from the stored text; NULL when they came from ingest (and are due, if text exists).
    themes_source = Column(String(8), nullable=True)
    tagged_entities = Column(Text)
    intent = Column(String)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    narrative_score = Column(Float, nullable=True)
    velocity_score = Column(Float, nullable=True)
    spread_score = Column(Float, nullable=True)
    # Last time the web was searched for echoes of this drop point. Separate from the
    # score columns because "we looked and found nothing" and "we never looked" are
    # different states, and only the second is worth spending another search on.
    mentions_checked_at = Column(DateTime(timezone=True), nullable=True)
    # The piece's own text (WORK_MODEL_SPEC §5, phase B). Capped at CONTENT_MAX_CHARS in
    # content_archive; the catalogue measured 2026-09-30 runs 5-11k characters a piece. Until
    # this the feeds delivered it and ingestion kept only a 2,000-character summary for themes,
    # so memory recall returned telemetry about the owner's writing and never the writing.
    content_text = Column(Text, nullable=True)
    # feed (the poll kept it), api (DEV / Substack by url), none (the platform gives no text)
    content_source = Column(String(16), nullable=True)
    content_fetched_at = Column(DateTime(timezone=True), nullable=True)
    # sha256 of content_text: the memory chunks carry it, so unchanged text is never re-written.
    content_hash = Column(String(64), nullable=True)
    # The content_hash the memory chunks were written from; differs from content_hash when they are due.
    content_memory_hash = Column(String(64), nullable=True)
    # The links the writer made in the piece, as written: kept from the raw body when it is fetched,
    # because `to_text` strips HTML and the `href`s with it (ARTICLE_ANSWERS_SPEC §3, decision 2).
    # None = not read yet; [] = read, and it links to nothing.
    # none_as_null: Python None must be SQL NULL ("not read yet"), never the JSON value null.
    content_links = Column(JSON(none_as_null=True), nullable=True)
    # Its share drafts (`share_drafts.py`): None = due, made, failed, cross_post (a copy: the earliest
    # one gets them), skipped (stored before the feature shipped: new pieces only, owner 2026-10-25).
    share_drafts = Column(String(16), nullable=True)
    # Its stored answers (`services/piece_answers.py`, ARTICLE_ANSWERS_SPEC phase B2): None = due, made,
    # failed, cross_post (a copy: the earliest one gets them), skipped (stored before B2: new pieces only,
    # owner 2026-11-08; an older piece gets answers when the owner asks).
    answers = Column(String(16), nullable=True)


class PingDB(Base):
    __tablename__ = "pings"
    id = Column(String, primary_key=True, index=True)
    drop_point_id = Column(String, ForeignKey("drop_points.id"))
    ping_type = Column(String)
    source_platform = Column(String)
    date_detected = Column(DateTime)
    connection_summary = Column(Text, nullable=True)
    external_url = Column(String, nullable=True)
    reaction_notes = Column(Text, nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    strength = Column(Float, default=1.0, nullable=False, server_default="1.0")
    connection_type = Column(String, default="direct", nullable=False, server_default="direct")

    # ★ Whether this page was checked and actually cites the drop point
    # (RIPPLE-PINGS-NOT-ECHOES-1). Detection's search provider is an answer engine: it returns
    # the sources it used to answer, which are topically related by construction and almost
    # never the piece searched for. Measured 2026-09-07: 1 of 256 pings pointed at a URL
    # plausibly connected to the author.
    #
    #   verified    — the page was fetched and contains the drop point's URL or title
    #   unverified  — it could not be fetched, or predates this column
    #
    # Only `verified` pings score. `unverified` is deliberately not "assume no": "we looked and
    # it does not cite you" and "we could not look" are different answers, and publishers who
    # refuse scripted requests (401/403/405/406/429/451) produce the second constantly.
    #
    # There is no `rejected` value in the table. A candidate that demonstrably fails
    # verification is never written — a page that does not cite you is not a ripple.
    # `server_default` as well as `default`: the migration (`pv1verify0001`) declares the DB
    # default, so a deploy that reached this column by `alembic upgrade` has it, while a fresh
    # deploy builds the table by `create_all` from THIS line and — before 2026-09-13 — did not.
    # The deploy-bootstrap guard's replay seed inserts without the column on purpose, to prove
    # existing rows accept the arriving default; it was the first raw INSERT to notice the two
    # paths disagree. `SCHEMA-DEFAULT-PARITY-1` has the rest of the pattern.
    verification = Column(
        String(16), default="unverified", server_default="unverified", nullable=False, index=True
    )
    verification_note = Column(Text, nullable=True)
