"""Core data records for shift parcel-counter streams."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Batch:
    """One parcel-count message emitted by a sorting chute."""

    chute: str
    minute: int
    parcels: int


@dataclass(frozen=True)
class ChuteIndex:
    """Sorted unique timestamps and prefix-sum totals for one chute."""

    minutes: tuple[int, ...]
    totals: tuple[int, ...]

    @property
    def total_parcels(self) -> int:
        return self.totals[-1] if self.totals else 0

    @property
    def active_span(self) -> tuple[int, int] | None:
        if not self.minutes:
            return None
        return (self.minutes[0], self.minutes[-1])
