from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Index, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.modules.accounts.models import Owned


class Period(Owned, Base):
    __tablename__ = "periods"
    __table_args__ = (
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="date_order"),
        CheckConstraint("NOT end_unknown OR end_date IS NULL", name="unknown_end"),
        UniqueConstraint("user_id", "start_date"),
        Index(
            "uq_periods_single_open",
            "user_id",
            unique=True,
            postgresql_where=text("end_date IS NULL AND NOT end_unknown"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    start_date: Mapped[date]
    end_date: Mapped[date | None]
    end_unknown: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    history_gap: Mapped[bool] = mapped_column(default=False)
    revision: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
