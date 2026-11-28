from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.modules.accounts.models import Owned


class Content(Base):
    __tablename__ = "recommendation_content"
    __table_args__ = (UniqueConstraint("slug", "version"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(40))
    version: Mapped[int]
    category: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text)
    precaution: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    source_checked_at: Mapped[date]
    reviewed_at: Mapped[date | None]
    review_status: Mapped[str] = mapped_column(String(20), default="draft")
    evidence_label: Mapped[str] = mapped_column(String(80))
    locale: Mapped[str] = mapped_column(String(10), default="en")


class Rule(Base):
    __tablename__ = "recommendation_rules"

    content_id: Mapped[UUID] = mapped_column(
        ForeignKey("recommendation_content.id", ondelete="CASCADE"),
        primary_key=True,
    )
    symptoms: Mapped[list[str]] = mapped_column(JSONB, default=list)
    phases: Mapped[list[str]] = mapped_column(JSONB, default=list)
    exclusions: Mapped[list[str]] = mapped_column(JSONB, default=list)
    excluded_contexts: Mapped[list[str]] = mapped_column(JSONB, default=list)
    dietary: Mapped[list[str]] = mapped_column(JSONB, default=list)
    priority: Mapped[int] = mapped_column(default=0)


class Feedback(Owned, Base):
    __tablename__ = "recommendation_feedback"
    __table_args__ = (UniqueConstraint("user_id", "content_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    content_id: Mapped[UUID] = mapped_column(ForeignKey("recommendation_content.id"))
    helpful: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
