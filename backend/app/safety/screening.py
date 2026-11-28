from typing import Literal

from app.knowledge.demo_v1 import PELVIC_PAIN, PERIOD_PAIN

SafetyFlag = Literal[
    "sudden_severe_pain",
    "faintness",
    "breathing_difficulty",
    "very_heavy_bleeding",
    "possible_pregnancy_with_pain",
    "self_harm_thoughts",
    "persistent_or_disruptive",
]

EMERGENCY = {"sudden_severe_pain", "faintness", "breathing_difficulty", "very_heavy_bleeding"}


def screen(flags: list[str], severity: int = 0) -> dict | None:
    selected = set(flags)
    if "self_harm_thoughts" in selected:
        return {
            "level": "urgent",
            "title": "Reach out for help now",
            "message": "If you might harm yourself or have already seriously hurt yourself, "
            "contact local emergency services now. Tell someone you trust and "
            "contact a mental health professional or crisis service for immediate support.",
            "source_url": None,
        }
    if selected & EMERGENCY:
        return {
            "level": "emergency",
            "title": "Get emergency help",
            "message": "Contact local emergency services or go to an emergency department now. "
            "Ask someone to help you get care.",
            "source_url": PELVIC_PAIN,
        }
    if "possible_pregnancy_with_pain" in selected:
        return {
            "level": "urgent",
            "title": "Get urgent medical advice",
            "message": "Contact a healthcare professional or urgent care promptly about pelvic "
            "pain and possible pregnancy.",
            "source_url": PELVIC_PAIN,
        }
    if "persistent_or_disruptive" in selected or severity >= 8:
        return {
            "level": "assessment",
            "title": "Consider a healthcare assessment",
            "message": "Contact a healthcare professional about severe, recurring, worsening, "
            "or disruptive symptoms.",
            "source_url": PERIOD_PAIN,
        }
    return None
