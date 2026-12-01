from importlib import import_module
import sys

from src import models, scores


def trial(a, b):
    return [
        models.Observation("Hill", 20, 20 + err)
        for err in a
    ] + [models.Observation("Bay", 20, 20 + b)]


def test_depot_contributions():
    assert scores.trial_score(trial([0, 0, 0], 12)) == 6.0


def test_headline_reaches_leaderboard():
    from src.leaderboard import build_leaderboard

    systems = {"Local": trial([0, 0, 0], 12), "Pooled": trial([4, 4, 4], 4)}
    entries = build_leaderboard(systems)
    assert [(e.system, e.score, e.margin_over_best) for e in entries] == [
        ("Pooled", 4.0, 0.0),
        ("Local", 6.0, 2.0),
    ]


def test_leaderboard_uses_trial_score(monkeypatch):
    seen = []

    def substitute(observations):
        rows = list(observations)
        seen.append(rows)
        return 17.25

    name = "src.leaderboard"
    import_module(name)
    monkeypatch.setattr(scores, "trial_score", substitute)
    monkeypatch.delitem(sys.modules, name)
    monkeypatch.delattr(sys.modules["src"], "leaderboard")
    feature = import_module(name)
    rows = trial([1], 3)
    entries = feature.build_leaderboard({"Trial": rows})
    assert len(entries) == 1
    assert entries[0].system == "Trial"
    assert entries[0].score == 17.25
    assert entries[0].margin_over_best == 0.0
    assert rows in seen
