import pytest

from src.leaderboard import LeaderboardEntry, build_leaderboard
from src.models import Observation


def test_ranked_systems_ties_and_margins():
    def rows(a, b):
        return [Observation("Hill", 20, 20 + a), Observation("Bay", 20, 20 + b)]

    systems = {"B": rows(3, 1), "C": rows(6, 2), "A": rows(0, 4)}
    assert build_leaderboard(systems) == [
        LeaderboardEntry("A", 2.0, 2, 2, 0.0),
        LeaderboardEntry("B", 2.0, 2, 2, 0.0),
        LeaderboardEntry("C", 4.0, 2, 2, 2.0),
    ]


def test_roster_mismatch_and_empty_records_raise():
    good = [Observation("Hill", 10, 11), Observation("Bay", 10, 12)]
    other = [Observation("Hill", 10, 11), Observation("Pier", 10, 12)]
    with pytest.raises(ValueError):
        build_leaderboard({"A": good, "B": other})
    with pytest.raises(ValueError):
        build_leaderboard({"A": good, "B": []})


def test_empty_roster():
    assert build_leaderboard({}) == []
