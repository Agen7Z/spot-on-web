from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.modules.accounts.models import Owned


class Prediction(Owned, Base):
    __tablename__ = "cycle_predictions"
    __table_args__ = (
        Index(
            "uq_cycle_predictions_current",
            "user_id",
            unique=True,
            postgresql_where=text("superseded_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    anchor_period_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("periods.id", ondelete="SET NULL"),
        index=True,
    )
    anchor_start: Mapped[date | None]
    predicted_start: Mapped[date | None]
    window_start: Mapped[date | None]
    window_end: Mapped[date | None]
    history_count: Mapped[int]
    method: Mapped[str | None] = mapped_column(String(20))
    uncertainty: Mapped[str] = mapped_column(String(24))
    explanation: Mapped[str] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(String(24))
    algorithm_version: Mapped[str] = mapped_column(String(16))
    input_revision: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
