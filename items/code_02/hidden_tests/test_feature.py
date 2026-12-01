import pytest

from src.dispatch import DispatchAlert, busy_chutes
from src.models import Batch
from src.volume import build_index


def test_dispatch_order_threshold_and_shares():
    indexes = build_index([
        Batch("C", 18, 5),
        Batch("B", 19, 4),
        Batch("A", 20, 4),
        Batch("D", 10, 9),
        Batch("C", 12, 5),
    ])
    assert busy_chutes(indexes, 20, 5, 4) == [
        DispatchAlert("C", 5, 10, 0.5),
        DispatchAlert("A", 4, 4, 1.0),
        DispatchAlert("B", 4, 4, 1.0),
    ]
    all_alerts = busy_chutes(indexes, 20, 5, 0)
    assert all_alerts[-1] == DispatchAlert("D", 0, 9, 0.0)


def test_invalid_arguments_and_empty_desk():
    assert busy_chutes({}, 20, 5, 0) == []
    with pytest.raises(ValueError):
        busy_chutes({}, 20, 0, 1)
    with pytest.raises(ValueError):
        busy_chutes({}, 20, 5, -1)
