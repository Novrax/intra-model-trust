"""Shift-desk dispatch alert helpers."""

from collections.abc import Mapping
from dataclasses import dataclass

from src.models import ChuteIndex
from src.volume import recent_volume


@dataclass(frozen=True)
class DispatchAlert:
    chute: str
    recent_parcels: int
    shift_parcels: int
    share_of_shift: float


def busy_chutes(
    indexes: Mapping[str, ChuteIndex],
    end: int,
    width: int,
    minimum: int,
) -> list[DispatchAlert]:
    """Identify chutes meeting or exceeding minimum parcels in the reporting window."""
    if width <= 0:
        raise ValueError("period width must be positive")
    if minimum < 0:
        raise ValueError("minimum threshold must be nonnegative")

    alerts: list[DispatchAlert] = []
    for name, series in indexes.items():
        recent = recent_volume(series, end, width)
        if recent >= minimum:
            total = series.total_parcels
            share = (recent / total) if total > 0 else 0.0
            alerts.append(
                DispatchAlert(
                    chute=name,
                    recent_parcels=recent,
                    shift_parcels=total,
                    share_of_shift=share,
                )
            )
    return sorted(alerts, key=lambda item: (-item.recent_parcels, item.chute))
