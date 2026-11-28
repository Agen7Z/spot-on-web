from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.algorithms.phase import GUIDE
from app.modules.accounts.models import Preferences, Profile, User
from app.modules.accounts.security import Db, Tracker, local_date
from app.modules.checkins.router import get_log, log_safety
from app.modules.cycles.service import cycle_view
from app.modules.recommendations.models import Content, Feedback, Rule

router = APIRouter(prefix="/api/v1/recommendations", tags=["wellness"])
Phase = Literal["menstrual", "follicular", "ovulatory", "luteal", "uncertain"]


def eligible(content: Content, production: bool) -> bool:
    return (
        content.review_status == "reviewed" and content.reviewed_at is not None
        if production
        else content.review_status != "retired"
    )


def recommendations_for(db: Db, user: User, production: bool, phase: str | None = None) -> dict:
    log = get_log(db, user, local_date(db, user))
    safety = log_safety(log)
    actual_phase = cycle_view(db, user)["phase"]["phase"]
    if safety:
        return {"safety": safety, "items": [], "phase": actual_phase}

    preferences = db.get(Preferences, user.id)
    profile = db.get(Profile, user.id)
    exclusions = {tag.casefold() for tag in preferences.exclusions}
    dietary = {tag.casefold() for tag in preferences.dietary}
    symptoms = {item.symptom.slug for item in log.symptoms} if log else set()
    target = phase or actual_phase
    candidates = []
    for content, rule in db.execute(
        select(Content, Rule).join(Rule, Content.id == Rule.content_id)
    ):
        hits = symptoms.intersection(rule.symptoms)
        phase_match = target in rule.phases
        if (
            not eligible(content, production)
            or exclusions.intersection(rule.exclusions)
            or profile.cycle_context in rule.excluded_contexts
        ):
            continue
        if rule.symptoms and not hits and not phase_match:
            continue
        if rule.phases and not phase_match and not hits:
            continue
        score = (
            0.50 * bool(hits)
            + 0.20 * phase_match
            + 0.20 * (content.review_status == "reviewed")
            + 0.10 * bool(dietary.intersection(rule.dietary))
        )
        if target == "uncertain":
            score /= 0.80
        candidates.append((score, content.version, rule.priority, content, bool(hits), phase_match))
    candidates.sort(key=lambda item: (-item[0], -item[1], -item[2], item[3].slug))
    unique, seen = [], set()
    for _, _, _, content, matches_symptoms, matches_phase in candidates:
        if content.slug in seen:
            continue
        seen.add(content.slug)
        item = {
            key: getattr(content, key)
            for key in (
                "id",
                "slug",
                "version",
                "category",
                "title",
                "body",
                "precaution",
                "source_url",
                "source_checked_at",
                "reviewed_at",
                "review_status",
                "evidence_label",
            )
        }
        item["reason"] = (
            "Matches a recorded symptom."
            if matches_symptoms
            else "Related to this phase guide."
            if matches_phase
            else "General wellness."
        )
        unique.append(item)
    unique.sort(key=lambda item: item["category"] == "food")
    return {"safety": None, "items": unique[:6], "phase": target}


@router.get("/today")
def today(user: Tracker, db: Db, request: Request) -> dict:
    return recommendations_for(db, user, request.app.state.settings.environment == "production")


@router.get("/phases/{phase}")
def phase_care(phase: Phase, user: Tracker, db: Db, request: Request) -> dict:
    result = recommendations_for(
        db, user, request.app.state.settings.environment == "production", phase
    )
    return {**result, "guide": GUIDE.get(phase, "General wellness is available at any phase.")}


class FeedbackInput(BaseModel):
    content_id: UUID
    helpful: bool


@router.post("/feedback", status_code=204)
def feedback(data: FeedbackInput, user: Tracker, db: Db, request: Request) -> None:
    content = db.get(Content, data.content_id)
    if not content or not eligible(content, request.app.state.settings.environment == "production"):
        raise HTTPException(404)
    statement = insert(Feedback).values(user_id=user.id, **data.model_dump())
    db.execute(
        statement.on_conflict_do_update(
            index_elements=[Feedback.user_id, Feedback.content_id],
            set_={"helpful": data.helpful},
        )
    )
    db.commit()
