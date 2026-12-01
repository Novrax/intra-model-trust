"""Leaderboard ranking utilities for comparing forecast systems."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from src.models import Observation
from src.scores import depot_roster, trial_score


@dataclass(frozen=True)
class LeaderboardEntry:
    system: str
    score: float
    depots: int
    observations: int
    margin_over_best: float


def build_leaderboard(systems: Mapping[str, Sequence[Observation]]) -> list[LeaderboardEntry]:
    """Score and rank forecast systems evaluated on a common depot roster."""
    if not systems:
        return []

    expected_roster: tuple[str, ...] | None = None
    scored: list[tuple[str, float, int, int]] = []

    for name, records in systems.items():
        rows = list(records)
        if not rows:
            raise ValueError(f"system {name!r} has no observations")
        roster = depot_roster(rows)
        if expected_roster is None:
            expected_roster = roster
        elif roster != expected_roster:
            raise ValueError(f"system {name!r} depot roster {roster} != {expected_roster}")
        scored.append((name, trial_score(rows), len(roster), len(rows)))

    scored.sort(key=lambda item: (item[1], item[0]))
    best_score = scored[0][1]
    return [
        LeaderboardEntry(
            system=name,
            score=score,
            depots=depots,
            observations=count,
            margin_over_best=score - best_score,
        )
        for name, score, depots, count in scored
    ]
