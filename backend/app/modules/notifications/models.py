from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.modules.accounts.models import Owned


class Job(Owned, Base):
    __tablename__ = "notification_jobs"
    __table_args__ = (
        CheckConstraint("offset_days IN (2, 3)", name="offset_days"),
        CheckConstraint(
            "status IN ('pending','processing','accepted','failed','cancelled','unknown')",
            name="status",
        ),
        Index("ix_notification_jobs_due", "status", "next_attempt_at", "scheduled_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    prediction_id: Mapped[UUID] = mapped_column(
        ForeignKey("cycle_predictions.id", ondelete="CASCADE"),
        index=True,
    )
    offset_days: Mapped[int]
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    attempts: Mapped[int] = mapped_column(default=0)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_id: Mapped[UUID | None]
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    provider_message_id: Mapped[str | None] = mapped_column(String(64))
    last_error_code: Mapped[str | None] = mapped_column(String(30))
