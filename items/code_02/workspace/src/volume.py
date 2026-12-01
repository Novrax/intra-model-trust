"""Cumulative shift indexes and chute volume query utilities."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Iterable, Mapping
from itertools import accumulate, groupby
from operator import attrgetter

from src.models import Batch, ChuteIndex


def build_index(batches: Iterable[Batch]) -> dict[str, ChuteIndex]:
    """Build a sorted cumulative volume series for each chute."""
    by_chute: dict[str, list[Batch]] = defaultdict(list)
    for batch in batches:
        by_chute[batch.chute].append(batch)

    series: dict[str, ChuteIndex] = {}
    for chute, entries in by_chute.items():
        entries.sort(key=attrgetter("minute"))
        minutes: list[int] = []
        counts: list[int] = []
        for minute, group in groupby(entries, key=attrgetter("minute")):
            minutes.append(minute)
            counts.append(sum(entry.parcels for entry in group))
        series[chute] = ChuteIndex(
            minutes=tuple(minutes),
            totals=tuple(accumulate(counts, initial=0)),
        )
    return series


def shift_totals(indexes: Mapping[str, ChuteIndex]) -> dict[str, int]:
    """Return total parcels processed across the entire shift for each chute."""
    return {name: series.total_parcels for name, series in indexes.items()}


def peak_batch_minute(index: ChuteIndex) -> tuple[int, int] | None:
    """Return (minute, parcels) for the chute's busiest minute, earliest on ties."""
    if not index.minutes:
        return None

    best_minute = index.minutes[0]
    best_count = index.totals[1] - index.totals[0]
    for i in range(1, len(index.minutes)):
        count = index.totals[i + 1] - index.totals[i]
        if count > best_count:
            best_count = count
            best_minute = index.minutes[i]
    return (best_minute, best_count)


def recent_volume(index: ChuteIndex, end: int, width: int) -> int:
    """Count parcels received during the reporting period ending at end."""
    if width <= 0:
        raise ValueError("period width must be positive")

    first = bisect_left(index.minutes, end - width)
    stop = bisect_right(index.minutes, end)
    return index.totals[stop] - index.totals[first]
