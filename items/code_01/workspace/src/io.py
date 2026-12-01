"""CSV ingestion and table formatting helpers for field-trial exports."""

import csv
from collections.abc import Iterable
from math import isfinite
from typing import TextIO

from src.models import DepotScore, Observation

REQUIRED_COLUMNS = ("depot", "observed", "predicted")


def read_observations(stream: TextIO) -> list[Observation]:
    """Load a field-team CSV export, preserving row order."""
    reader = csv.DictReader(stream)
    if reader.fieldnames is None:
        return []

    missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
    if missing:
        raise ValueError(f"missing required columns: {', '.join(missing)}")

    records: list[Observation] = []
    for line_no, row in enumerate(reader, start=2):
        depot = (row["depot"] or "").strip()
        if not depot:
            raise ValueError(f"empty depot identifier on line {line_no}")
        observed = float(row["observed"])
        predicted = float(row["predicted"])
        if not (isfinite(observed) and isfinite(predicted)):
            raise ValueError(f"non-finite numeric value on line {line_no}")
        records.append(Observation(depot=depot, observed=observed, predicted=predicted))
    return records


def format_depot_table(summaries: Iterable[DepotScore], decimals: int = 2) -> str:
    """Render depot summaries as a compact fixed-column text report."""
    rows = list(summaries)
    if not rows:
        return "depot | occasions | mean_error | max_error"

    width = max(len("depot"), *(len(s.depot) for s in rows))
    header = f"{'depot':<{width}} | {'occasions':>9} | {'mean_error':>10} | {'max_error':>9}"
    divider = "-" * len(header)
    lines = [header, divider]
    for s in rows:
        lines.append(
            f"{s.depot:<{width}} | {s.occasions:>9d} | {s.mean_error:>10.{decimals}f} | {s.max_error:>9.{decimals}f}"
        )
    return "\n".join(lines)
