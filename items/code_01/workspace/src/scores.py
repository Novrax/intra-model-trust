"""Depot-level and trial-level forecast scoring utilities."""

from collections import defaultdict
from collections.abc import Iterable
from math import fsum

from src.models import DepotScore, Observation


def _mean_absolute_error(observations: Iterable[Observation]) -> float:
    """Compute arithmetic mean absolute error across a nonempty sequence."""
    errors = [row.absolute_error for row in observations]
    if not errors:
        raise ValueError("at least one observation is required")
    return fsum(errors) / len(errors)


def depot_roster(observations: Iterable[Observation]) -> tuple[str, ...]:
    """Return the sorted unique depot identifiers present in observations."""
    return tuple(sorted({row.depot for row in observations}))


def depot_scores(observations: Iterable[Observation]) -> list[DepotScore]:
    """Return one error summary per participating depot in identifier order."""
    grouped: dict[str, list[Observation]] = defaultdict(list)
    for row in observations:
        grouped[row.depot].append(row)

    summaries: list[DepotScore] = []
    for depot, rows in sorted(grouped.items()):
        summaries.append(
            DepotScore(
                depot=depot,
                occasions=len(rows),
                mean_error=_mean_absolute_error(rows),
                max_error=max(r.absolute_error for r in rows),
            )
        )
    return summaries


def trial_score(observations: Iterable[Observation]) -> float:
    """Return the headline trial score in crates."""
    rows = list(observations)
    if not rows:
        raise ValueError("a trial needs at least one observation")
    return _mean_absolute_error(rows)
