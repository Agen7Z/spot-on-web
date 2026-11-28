from datetime import date, timedelta

from app.algorithms.prediction import Forecast

GUIDE = {
    "menstrual": (
        "Recorded bleeding is the calendar basis for this segment. "
        "It overlaps the start of the follicular phase."
    ),
    "follicular": "The guide labels the post-bleeding part of the follicular phase separately.",
    "ovulatory": (
        "Calendar dates can give a rough estimate of when ovulation might occur. "
        "Actual ovulation can vary."
    ),
    "luteal": "This tentative segment follows the rough ovulation estimate. Its length can vary.",
}


def estimate_phase(
    today: date,
    prediction: Forecast,
    *,
    bleeding: bool,
    anchor: date | None,
) -> dict:
    if bleeding:
        return {"phase": "menstrual", "basis": "recorded", "explanation": GUIDE["menstrual"]}
    if (
        prediction.uncertainty != "estimated"
        or prediction.predicted_start is None
        or today >= prediction.predicted_start
        or anchor is None
        or today < anchor
    ):
        return {
            "phase": "uncertain",
            "basis": "unknown",
            "explanation": "Available dates do not support a useful calendar phase estimate.",
        }
    ovulation = prediction.predicted_start - timedelta(days=14)
    if today < ovulation:
        phase = "follicular"
    elif today == ovulation:
        phase = "ovulatory"
    else:
        phase = "luteal"
    return {
        "phase": phase,
        "basis": "estimated",
        "explanation": GUIDE[phase],
        "estimated_ovulation": ovulation,
    }
