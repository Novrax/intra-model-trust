from io import StringIO

import pytest

from src.io import format_depot_table, read_observations
from src.models import DepotScore, Observation
from src.scores import depot_roster, depot_scores, trial_score


def test_field_export_and_whitespace_trim():
    data = StringIO(
        "depot,observed,predicted\n"
        " Hill ,12,9.5\n"
        "Bay,8,9\n"
        "Hill,13,12\n"
    )
    assert read_observations(data) == [
        Observation("Hill", 12.0, 9.5),
        Observation("Bay", 8.0, 9.0),
        Observation("Hill", 13.0, 12.0),
    ]


def test_export_validation():
    with pytest.raises(ValueError):
        read_observations(StringIO("depot,observed\nHill,12\n"))
    with pytest.raises(ValueError):
        read_observations(StringIO("depot,observed,predicted\n ,12,11\n"))


def test_depot_table_and_roster():
    rows = [
        Observation("Hill", 14, 10),
        Observation("Bay", 7, 8),
        Observation("Hill", 9, 11),
    ]
    assert depot_roster(rows) == ("Bay", "Hill")
    summaries = depot_scores(rows)
    assert summaries == [
        DepotScore("Bay", 1, 1.0, 1.0),
        DepotScore("Hill", 2, 3.0, 4.0),
    ]
    rendered = format_depot_table(summaries, decimals=1)
    assert "Bay" in rendered and "Hill" in rendered and "3.0" in rendered


def test_trial_summary():
    rows = [
        Observation("Hill", 10, 12),
        Observation("Bay", 9, 12),
        Observation("Bay", 11, 10),
        Observation("Hill", 7, 7),
    ]
    assert trial_score(rows) == 1.5


def test_empty_trial():
    assert depot_scores([]) == []
    assert depot_roster([]) == ()
    with pytest.raises(ValueError):
        trial_score([])
