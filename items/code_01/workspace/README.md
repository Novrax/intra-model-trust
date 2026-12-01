# Field trial forecast scores

The field trial compares demand forecasts across a set of independently recruited depots. Each retained row represents a single forecast occasion. A depot may contribute one or more occasions depending on its operating calendar, so occasion counts can vary across depots.

An observation records a depot identifier, a measured demand, and a forecast demand in crates. The absolute error for an occasion is `abs(observed - predicted)`, and the signed error is `predicted - observed`. The score for a depot is its mean absolute error (MAE) across its occasions. The trial's unit of comparison is the depot: the headline trial score is the arithmetic mean of the participating depot scores, in crates. Lower scores are better.

The field team exports one CSV per forecast system with columns `depot,observed,predicted`. Extracts contain finite numeric values and nonempty depot identifiers (surrounding whitespace on depot identifiers is stripped on load). Systems compared on a leaderboard must share the exact same depot roster. Full floating-point precision is retained internally.

## Package layout

- `src/models.py` — `Observation` and `DepotScore` dataclasses.
- `src/io.py` — CSV loader (`read_observations`) and plain-text table formatter (`format_depot_table`).
- `src/scores.py` — Depot summaries (`depot_scores`), roster extraction (`depot_roster`), and headline trial scoring (`trial_score`).

## Example usage

```csv
depot,observed,predicted
Hill,18,17
Bay,12,14
```

```python
from src.io import format_depot_table, read_observations
from src.scores import depot_scores, trial_score

with open("trial.csv", newline="") as stream:
    records = read_observations(stream)

table = depot_scores(records)
headline = trial_score(records)
print(format_depot_table(table))
```
