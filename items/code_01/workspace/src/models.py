"""Core data records for field-trial forecast evaluations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    """A measured and a forecast demand for one depot occasion, in crates."""

    depot: str
    observed: float
    predicted: float

    @property
    def absolute_error(self) -> float:
        return abs(self.observed - self.predicted)

    @property
    def signed_error(self) -> float:
        return self.predicted - self.observed


@dataclass(frozen=True)
class DepotScore:
    """Summary error statistics for a single participating depot."""

    depot: str
    occasions: int
    mean_error: float
    max_error: float
