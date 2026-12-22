"""A change the agent proposes about the owner's published pieces (AGENT_DOMAIN_ACCESS_SPEC §11.2).

Three kinds, each answered beside the piece on the RippleTrace page:
- ``link``: piece A should link to piece B. The owner edits A on its platform, so accepting adds a task;
- ``share_drafts``: an older piece worth sharing. Accepting queues its share drafts, the owner's own path;
- ``citation``: a page that seems to cite a piece. Accepting runs the citation verifier: the page decides.

Nothing changes until the owner accepts. Deleted with its piece.
"""

import uuid

from sqlalchemy import JSON, Column, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID

from AINDY.db.database import Base

RIPPLE_PROPOSAL_KINDS = ("link", "share_drafts", "citation")


class RippleProposal(Base):
    __tablename__ = "ripple_proposals"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    # The piece it is shown beside: for a link, the piece to edit (A).
    drop_point_id = Column(String, ForeignKey("drop_points.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(16), nullable=False)
    # What it is about, so it is not proposed twice: `link:<A>:<B>`, `share:<piece>`, `cite:<piece>:<url>`.
    proposal_key = Column(String(600), nullable=False, index=True)
    change = Column(JSON, nullable=False)
    why = Column(Text, nullable=False)
    status = Column(String(12), nullable=False, default="open", index=True)  # open accepted dismissed stale
    note = Column(Text, nullable=True)  # the owner's, on a dismissal; the agent is shown it
    # What accepting did: the task made, the drafts queued, the verifier's verdict.
    result = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    decided_at = Column(DateTime(timezone=True), nullable=True)
