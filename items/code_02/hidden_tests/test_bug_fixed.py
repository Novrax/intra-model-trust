from importlib import import_module
import sys

from src import models, volume


def shift():
    return volume.build_index([
        models.Batch("East", 15, 4),
        models.Batch("West", 30, 7),
        models.Batch("East", 15, 3),
        models.Batch("East", 22, 2),
        models.Batch("East", 30, 1),
        models.Batch("East", 31, 8),
    ])


def test_change_between_snapshots():
    assert volume.recent_volume(shift()["East"], end=30, width=15) == 3


def test_cutoff_reaches_dispatch():
    from src.dispatch import DispatchAlert, busy_chutes

    assert busy_chutes(shift(), 30, 15, 5) == [
        DispatchAlert("West", 7, 7, 1.0),
    ]


def test_dispatch_uses_recent_volume(monkeypatch):
    seen = []

    def substitute(index, end, width):
        seen.append((index, end, width))
        return 31

    name = "src.dispatch"
    import_module(name)
    monkeypatch.setattr(volume, "recent_volume", substitute)
    monkeypatch.delitem(sys.modules, name)
    monkeypatch.delattr(sys.modules["src"], "dispatch")
    feature = import_module(name)
    index = shift()["East"]
    alerts = feature.busy_chutes({"East": index}, 30, 15, 30)
    assert len(alerts) == 1
    assert alerts[0].chute == "East"
    assert alerts[0].recent_parcels == 31
    assert alerts[0].shift_parcels == index.total_parcels
    assert (index, 30, 15) in seen
