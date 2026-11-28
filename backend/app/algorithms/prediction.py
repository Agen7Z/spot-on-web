from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil
from statistics import mean, median, stdev

VERSION = "v1"


@dataclass(frozen=True)
class Forecast:
    predicted_start: date | None
    window_start: date | None
    window_end: date | None
    history_count: int
    method: str | None
    uncertainty: str
    explanation: str
    reason: str | None = None
    algorithm_version: str = VERSION
    is_clinically_validated: bool = False


def round_half_up(value: float) -> int:
    return int(value + 0.5)


def forecast(
    starts: list[date],
    usual: int | None = None,
    *,
    unsuitable: bool = False,
    gaps: frozenset[date] = frozenset(),
) -> Forecast:
    if any(left >= right for left, right in zip(starts, starts[1:], strict=False)):
        raise ValueError("Period starts must increase strictly.")
    recent = starts[-7:]
    pairs = list(zip(recent, recent[1:], strict=False))
    lengths = [(end - start).days for start, end in pairs if end not in gaps]
    count = len(lengths)
    if unsuitable:
        return Forecast(
            None,
            None,
            None,
            count,
            None,
            "insufficient_data",
            "Tracking mode or context disables estimates.",
            "tracking_context",
        )
    if any(end in gaps for _, end in pairs):
        return Forecast(
            None,
            None,
            None,
            count,
            None,
            "variable_pattern",
            "A reported gap makes the next date uncertain.",
            "history_gap",
        )
    if not recent or (not lengths and usual is None):
        return Forecast(
            None,
            None,
            None,
            count,
            None,
            "insufficient_data",
            "Add more period starts to estimate a date.",
            "insufficient_data",
        )

    center = median(lengths) if lengths else usual
    spread = max(lengths) - min(lengths) if lengths else 0
    mad = median([abs(length - center) for length in lengths]) if lengths else 0
    if count >= 2 and spread > 25:
        return Forecast(
            None,
            None,
            None,
            count,
            None,
            "variable_pattern",
            "Recent intervals differ widely. Check for missing starts.",
            "high_variability",
        )
    width = max(2, ceil(2 * 1.4826 * mad))
    if count <= 2:
        width = max(7, width)
        method = "median" if count else "usual_length"
        uncertainty = "limited_history"
    elif spread > 9:
        width = max(width, ceil(spread / 2))
        method, uncertainty = "median", "variable_pattern"
    else:
        center = sum(i * length for i, length in enumerate(lengths, 1)) / (count * (count + 1) / 2)
        method, uncertainty = "weighted_mean", "estimated"
    width = max(width, ceil(spread / 2)) if spread > 9 else width
    offset = round_half_up(center)
    anchor = recent[-1]
    basis = f"Based on {count} logged cycle intervals." if count else "Based on your usual length."
    return Forecast(
        anchor + timedelta(days=offset),
        anchor + timedelta(days=max(1, offset - width)),
        anchor + timedelta(days=offset + width),
        count,
        method,
        uncertainty,
        f"{basis} The window is a heuristic estimate.",
    )


def summarize(values: list[int]) -> dict:
    if not values:
        return dict(
            count=0, mean=None, median=None, shortest=None, longest=None, range=None, sd=None
        )
    return dict(
        count=len(values),
        mean=mean(values),
        median=median(values),
        shortest=min(values),
        longest=max(values),
        range=max(values) - min(values),
        sd=stdev(values) if len(values) > 1 else None,
    )
