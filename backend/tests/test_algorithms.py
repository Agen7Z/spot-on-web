from datetime import date, timedelta

import pytest

from app.algorithms.phase import estimate_phase
from app.algorithms.prediction import forecast, round_half_up


def starts_from(start, lengths):
    starts = [start]
    for length in lengths:
        starts.append(starts[-1] + timedelta(days=length))
    return starts


def test_weighted_example_and_rounding():
    starts = starts_from(date(2024, 2, 29), [28, 30, 27, 29, 28, 31])
    result = forecast(starts)
    assert result.predicted_start == starts[-1] + timedelta(days=29)
    assert result.history_count == 6 and result.method == "weighted_mean"
    assert round_half_up(28.5) == 29


def test_median_limited_and_variable_windows():
    starts = starts_from(date(2024, 1, 31), [24, 29, 38])
    estimate = forecast(starts)
    assert estimate.method == "median"
    assert estimate.uncertainty == "variable_pattern"
    assert estimate.window_end - estimate.predicted_start >= timedelta(days=7)
    assert forecast(starts[:1], usual=29).method == "usual_length"
    assert forecast(starts[:2]).window_end - forecast(starts[:2]).predicted_start == timedelta(
        days=7
    )
    assert forecast(starts_from(starts[0], [20, 60])).reason == "high_variability"


def test_history_gaps_and_phase():
    starts = starts_from(date(2024, 2, 29), [28, 28, 29])
    assert forecast(starts, gaps=frozenset({starts[-1]})).reason == "history_gap"
    assert forecast(starts, unsuitable=True).reason == "tracking_context"
    assert forecast([]).predicted_start is None
    guessed = forecast(starts)
    assert (
        estimate_phase(starts[-1], guessed, bleeding=True, anchor=starts[-1])["basis"] == "recorded"
    )
    assert (
        estimate_phase(guessed.predicted_start, guessed, bleeding=False, anchor=starts[-1])["phase"]
        == "uncertain"
    )
    with pytest.raises(ValueError):
        forecast([starts[0], starts[0]])
