from datetime import date
from uuid import NAMESPACE_URL, uuid5

SYMPTOM_DATA = {
    "cramps": "Cramps",
    "pelvic-pain": "Pelvic pain",
    "back-pain": "Back pain",
    "headache": "Headache",
    "bloating": "Bloating",
    "fatigue": "Fatigue",
    "acne": "Acne",
    "breast-tenderness": "Breast tenderness",
    "nausea": "Nausea",
    "constipation": "Constipation",
    "diarrhea": "Diarrhea",
    "cravings": "Cravings",
    "sleep-changes": "Sleep changes",
    "mood-changes": "Mood changes",
}

PERIOD_PAIN = "https://www.nhs.uk/symptoms/period-pain/"
PELVIC_PAIN = "https://www.nhs.uk/symptoms/pelvic-pain/"
EATWELL = "https://www.nhs.uk/live-well/eat-well/food-guidelines-and-food-labels/the-eatwell-guide/"
CONSTIPATION = "https://www.nhs.uk/conditions/constipation/"


def stable_id(slug):
    return uuid5(NAMESPACE_URL, f"https://spot-on.invalid/demo-v1/{slug}")


def symptom_rows():
    return [
        dict(id=stable_id(slug), slug=slug, display_name=name, active=True)
        for slug, name in SYMPTOM_DATA.items()
    ]


def card(slug, category, title, body, source, *, precaution=None):
    return dict(
        id=stable_id(slug),
        slug=slug,
        version=1,
        category=category,
        title=title,
        body=body,
        precaution=precaution,
        source_url=source,
        source_checked_at=date(2026, 11, 28),
        reviewed_at=None,
        review_status="draft",
        evidence_label="Public health guidance",
        locale="en",
    )


CONTENT = [
    card(
        "wrapped-warmth",
        "self-care",
        "Try gentle warmth",
        "A warm shower or a wrapped heat pad is an option for ordinary period cramps.",
        PERIOD_PAIN,
        precaution="Keep a layer between the pad and your skin.",
    ),
    card(
        "comfortable-movement",
        "activity",
        "Move at a comfortable pace",
        "If you feel up to it, try a short walk or other gentle activity you enjoy.",
        PERIOD_PAIN,
        precaution="Stop if the activity worsens your pain.",
    ),
    card(
        "balanced-meals",
        "food",
        "Build a balanced meal",
        "Combine a grain, vegetables and a protein food you already tolerate.",
        EATWELL,
    ),
    card(
        "dal-and-rice",
        "food",
        "Try dal with rice and vegetables",
        "Lentils are one protein option. Choose foods that fit your preferences and exclusions.",
        EATWELL,
    ),
    card(
        "gradual-fibre",
        "food",
        "Add fibre gradually",
        "When tolerated, try adding a portion of fibre-rich fruit such as berries gradually.",
        CONSTIPATION,
    ),
    card(
        "ongoing-pelvic-pain",
        "precaution",
        "Get recurring pelvic pain checked",
        "Arrange a healthcare visit if pelvic pain keeps coming back or does not go away.",
        PELVIC_PAIN,
    ),
]


def rule(slug, *, symptoms=(), phases=(), exclusions=(), contexts=(), dietary=(), priority=0):
    return dict(
        content_id=stable_id(slug),
        symptoms=list(symptoms),
        phases=list(phases),
        exclusions=list(exclusions),
        excluded_contexts=list(contexts),
        dietary=list(dietary),
        priority=priority,
    )


RULES = [
    rule(
        "wrapped-warmth",
        symptoms=("cramps", "back-pain"),
        phases=("menstrual",),
        contexts=("pregnancy",),
        priority=2,
    ),
    rule(
        "comfortable-movement",
        symptoms=("cramps", "back-pain"),
        phases=("menstrual",),
        contexts=("pregnancy",),
        priority=1,
    ),
    rule("balanced-meals"),
    rule(
        "dal-and-rice",
        symptoms=("fatigue", "cravings"),
        exclusions=("lentils", "legumes", "dal", "rice"),
        dietary=("vegetarian", "vegan"),
        priority=1,
    ),
    rule("gradual-fibre", symptoms=("constipation",), exclusions=("berries", "fruit"), priority=1),
    rule("ongoing-pelvic-pain", symptoms=("pelvic-pain",), priority=1),
]
