"""CSV ingestion and plain-text summary formatting for shift exports."""

import csv
from collections.abc import Mapping
from typing import TextIO

from src.models import Batch, ChuteIndex

REQUIRED_COLUMNS = ("chute", "minute", "parcels")


def read_batches(stream: TextIO) -> list[Batch]:
    """Read a shift CSV export in its original row order."""
    reader = csv.DictReader(stream)
    if reader.fieldnames is None:
        return []

    missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
    if missing:
        raise ValueError(f"missing required columns: {', '.join(missing)}")

    batches: list[Batch] = []
    for line_no, row in enumerate(reader, start=2):
        chute = (row["chute"] or "").strip()
        if not chute:
            raise ValueError(f"empty chute identifier on line {line_no}")
        minute = int(row["minute"])
        parcels = int(row["parcels"])
        if parcels < 0:
            raise ValueError(f"negative parcel count on line {line_no}")
        batches.append(Batch(chute=chute, minute=minute, parcels=parcels))
    return batches


def format_shift_summary(indexes: Mapping[str, ChuteIndex]) -> str:
    """Render a compact summary table of total parcels and active span per chute."""
    if not indexes:
        return "chute | total_parcels | span"

    width = max(len("chute"), *(len(name) for name in indexes))
    header = f"{'chute':<{width}} | {'total_parcels':>13} | span"
    divider = "-" * len(header)
    lines = [header, divider]
    for name in sorted(indexes):
        series = indexes[name]
        span = "-" if series.active_span is None else f"{series.active_span[0]}..{series.active_span[1]}"
        lines.append(f"{name:<{width}} | {series.total_parcels:>13d} | {span}")
    return "\n".join(lines)
