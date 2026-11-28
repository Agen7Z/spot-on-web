"""Walk forward on deliberately synthetic cycle histories."""

import json
from collections import defaultdict
from datetime import date, timedelta
from statistics import mean, median

from app.algorithms.prediction import forecast, round_half_up

SERIES = {
    "steady": [28, 29, 27, 28, 30, 29, 28, 27, 29, 28, 30, 28],
    "variable": [25, 31, 27, 39, 31, 25, 38, 33, 27, 30, 39, 32],
    "gaps_in_lengths": [27, 29, 60, 28, 34, 31, 37, 29, 57, 26, 29, 28],
}


def evaluate():
    errors = defaultdict(list)
    windows = defaultdict(list)
    counts = defaultdict(int)
    for name, lengths in SERIES.items():
        starts = [date(2024, 1, 1)]
        for length in lengths:
            starts.append(starts[-1] + timedelta(days=length))
        for index in range(2, len(starts)):
            previous = starts[:index]
            observed = lengths[max(0, index - 7) : index - 1]
            category = (name, "1–2" if len(observed) <= 2 else "3–6")
            actual = starts[index]
            guess = forecast(previous)
            counts[category] += 1
            for method, offset in {
                "fixed_28": 28,
                "mean": round_half_up(mean(observed)),
                "median": round_half_up(median(observed)),
            }.items():
                errors[(*category, method)].append(
                    abs((previous[-1] + timedelta(days=offset) - actual).days)
                )
            if guess.predicted_start:
                errors[(*category, "adaptive")].append(abs((guess.predicted_start - actual).days))
                windows[category].append(
                    (
                        guess.window_start <= actual <= guess.window_end,
                        (guess.window_end - guess.window_start).days + 1,
                    )
                )
    return [
        dict(
            series=series,
            observed_intervals=history,
            method=method,
            count=len(values),
            available_cases=counts[(series, history)],
            mae=round(mean(values), 2),
            median_absolute_error=median(values),
            **(
                dict(
                    window_coverage=round(mean(hit for hit, _ in windows[(series, history)]), 3),
                    mean_window_width=round(
                        mean(width for _, width in windows[(series, history)]), 2
                    ),
                )
                if method == "adaptive"
                else {}
            ),
        )
        for (series, history, method), values in sorted(errors.items())
    ]


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
