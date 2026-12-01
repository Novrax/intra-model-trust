from io import StringIO

import pytest

from src.io import format_shift_summary, read_batches
from src.models import Batch, ChuteIndex
from src.volume import build_index, peak_batch_minute, recent_volume, shift_totals


def test_shift_export_and_validation():
    stream = StringIO(
        "chute,minute,parcels\n"
        " B ,17,8\n"
        "A,16,4\n"
        "A,16,3\n"
    )
    assert read_batches(stream) == [
        Batch("B", 17, 8),
        Batch("A", 16, 4),
        Batch("A", 16, 3),
    ]
    with pytest.raises(ValueError):
        read_batches(StringIO("chute,minute,parcels\nA,10,-1\n"))
    with pytest.raises(ValueError):
        read_batches(StringIO("chute,minute\nA,10\n"))


def test_index_orders_combines_and_summarises():
    indexes = build_index([
        Batch("B", 14, 2),
        Batch("A", 18, 1),
        Batch("A", 13, 4),
        Batch("A", 13, 6),
    ])
    assert indexes == {
        "A": ChuteIndex((13, 18), (0, 10, 11)),
        "B": ChuteIndex((14,), (0, 2)),
    }
    assert shift_totals(indexes) == {"A": 11, "B": 2}
    assert peak_batch_minute(indexes["A"]) == (13, 10)
    summary = format_shift_summary(indexes)
    assert "13..18" in summary and "11" in summary


def test_shift_queries():
    index = build_index([
        Batch("A", 3, 8),
        Batch("A", 8, 2),
        Batch("A", 11, 5),
    ])["A"]
    assert recent_volume(index, end=11, width=5) == 7
    assert recent_volume(index, end=2, width=10) == 0
    assert recent_volume(index, end=30, width=5) == 0


def test_invalid_period():
    index = build_index([Batch("A", 4, 2)])["A"]
    with pytest.raises(ValueError):
        recent_volume(index, end=4, width=0)


def test_shift_export_with_no_messages():
    batches = read_batches(StringIO("chute,minute,parcels\n"))
    assert build_index(batches) == {}
