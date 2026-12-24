import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID

from AINDY.db.database import Base


class CapacityDeclaration(Base):
    """A dated reading of what the person can spend and what goes out each month (CAPACITY_AND_RUNWAY_SPEC §5.3).

    Append-only: a reading is never edited, a newer one replaces it, and the person may delete one. Runway is derived on
    read and never stored. Capacity is feasibility, never achievement: nothing that scores reads this table (§5.5)."""

    __tablename__ = "capacity_declarations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    liquid_balance = Column(Float, nullable=False)   # available to spend, not net worth
    monthly_burn = Column(Float, nullable=False)     # outgoings per month, never net of income
    currency = Column(String(3), nullable=False, default="USD", server_default="USD")
    scope = Column(String(16), nullable=False, default="combined", server_default="combined")
    as_of = Column(Date, nullable=False)
    source = Column(String(16), nullable=False, default="declared", server_default="declared")
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
