# Algorithms and synthetic evaluation

## Period forecast

The estimator takes strictly increasing user-local period starts, an optional usual cycle length, and explicit tracking context. End dates are used for duration and recorded bleeding. The latest seven starts provide up to six consecutive intervals.

```text
if tracking context disables estimates: return unavailable
if the recent history contains a reported gap: return uncertain
if no starts or neither intervals nor a usual length: return insufficient data
if recent range > 25 days: return uncertain
if zero intervals: use the usual length
if one or two intervals or range > 9 days: use the median
otherwise: use the chronologically weighted mean
point = latest start + half-up rounded estimate
half-width = max(2, ceil(2 × 1.4826 × MAD))
expand for limited history and variable intervals, then bound the earliest offset at one day
```

The weighted mean is O(n) and median/MAD are O(n log n) for n ≤ 6. The worked example [28, 30, 27, 29, 28, 31] gives 611 ÷ 21, rounded to 29 days. Recent intervals with a reported gap remain in the journal and the analysis shows the gap. The 9-day change in method, 25-day suppression rule, and 7-day baseline change flag are engineering heuristics. The estimate does not roll forward when its window passes.

Storing each forecast revision supports evaluation against later recorded starts. The app reports accuracy when there are at least three chronological comparisons. History estimates provide a narrower input basis than population or clinical data. Simple statistics are interpretable with small personal histories and fit the available data.

## Phase, safety, and ranking

Recorded active bleeding takes precedence. Remaining phases are educational estimates when three or more sufficiently consistent intervals support a date. Ovulation is roughly positioned 14 days before the next estimated start. Calendar dates alone cannot establish actual ovulation or fertility.

The safety screen runs before care ranking. A flagged result suppresses ordinary suggestions. Remaining eligible suggestions are scored deterministically on symptom hit (0.50), phase match (0.20), review status (0.20), and preference match (0.10). An unknown phase omits the phase term and divides the remaining score by 0.80. Exclusions and context filters run before scoring. Catalog sorting is O(k log k).

## Reminder scheduling

The worker resolves the preferred local wall time into UTC. For DST overlaps it uses the first occurrence. For nonexistent wall times it advances to the first valid minute. Database row locks prevent concurrent claims. Each claim carries a lease and random identifier. The fake mailbox write and accepted job state commit together. Ambiguous outcomes are recorded and require reconciliation before any future external adapter retries.

## Synthetic walk-forward benchmark

Run `uv run --locked python -m app.algorithms.evaluate` in `backend`. The script predicts each held-out start from earlier starts only and reports MAE, median absolute error, window coverage, and width by synthetic series and history size. The table shows the 3–6 interval group.

| Synthetic series | Adaptive MAE | Fixed 28 MAE | Mean MAE | Median MAE | Adaptive window coverage and mean width |
| --- | ---: | ---: | ---: | ---: | --- |
| Steady | 1.00 | 0.78 | 1.11 | 1.11 | 9/9, 5.67 days |
| Variable | 5.00 | 5.56 | 4.56 | 5.11 | 8/9, 25.67 days |
| Wide intervals, possible missing history | Withheld 9/9 | 5.67 | 8.00 | 6.22 | No windows issued |

The baselines outperform the adaptive estimator in some synthetic groups. The wide variable windows and withheld estimates are observable tradeoffs. The benchmark does not establish real-world accuracy or clinical validity.
