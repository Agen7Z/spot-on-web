from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.modules.accounts.models import Owned


class Symptom(Base):
    __tablename__ = "symptom_catalog"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(30), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    active: Mapped[bool] = mapped_column(default=True)


class DailyLog(Owned, Base):
    __tablename__ = "daily_logs"
    __table_args__ = (UniqueConstraint("user_id", "local_date"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    local_date: Mapped[date]
    flow: Mapped[str | None] = mapped_column(String(12))
    mood: Mapped[str | None] = mapped_column(String(24))
    sleep_hours: Mapped[float | None]
    notes: Mapped[str | None] = mapped_column(Text)
    no_symptoms: Mapped[bool] = mapped_column(default=False)
    safety_flags: Mapped[list[str]] = mapped_column(JSONB, default=list)
    revision: Mapped[int] = mapped_column(default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    symptoms: Mapped[list["SymptomEntry"]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )


class SymptomEntry(Base):
    __tablename__ = "symptom_logs"
    __table_args__ = (CheckConstraint("severity BETWEEN 1 AND 10", name="severity"),)

    daily_log_id: Mapped[UUID] = mapped_column(
        ForeignKey("daily_logs.id", ondelete="CASCADE"),
        primary_key=True,
    )
    symptom_id: Mapped[UUID] = mapped_column(ForeignKey("symptom_catalog.id"), primary_key=True)
    severity: Mapped[int]
    duration_hours: Mapped[int | None]
    qualifiers: Mapped[list[str]] = mapped_column(JSONB, default=list)
    symptom: Mapped[Symptom] = relationship(lazy="joined")
