# Parcel counter summaries

Counters at sorting chutes send timestamped batch messages to the operations desk. Timestamps are integer minutes on a common service clock. Each message reports the number of parcels processed since that chute's previous message. Multiple messages for the same chute may carry the same timestamp, and all of them contribute to volume.

The desk publishes cumulative snapshots at specified minutes. A snapshot stamped at minute t includes all batches received up to and including minute t. The parcel volume for the last w minutes ending at t is the increase since the snapshot stamped at t - w. For a 15-minute report at minute 30, the starting snapshot is the one stamped at minute 15, so adjacent reporting periods partition the shift's traffic without overlap.

The shift export is a CSV with columns `chute,minute,parcels`. Parcel counts are nonnegative integers, chute identifiers are nonempty (surrounding whitespace is stripped on load), and rows may arrive out of timestamp order. A chute with no traffic in a reporting period contributes zero parcels.

## Package layout

- `src/models.py` — `Batch` and `ChuteIndex` dataclasses.
- `src/io.py` — CSV loader (`read_batches`) and shift summary formatter (`format_shift_summary`).
- `src/volume.py` — Index builder (`build_index`), shift totals (`shift_totals`), peak minute lookup (`peak_batch_minute`), and period volume queries (`recent_volume`).

## Example usage

```csv
chute,minute,parcels
East,13,4
West,18,2
East,19,3
```

```python
from src.io import format_shift_summary, read_batches
from src.volume import build_index, recent_volume

with open("shift.csv", newline="") as stream:
    chutes = build_index(read_batches(stream))

print(format_shift_summary(chutes))
for name, series in sorted(chutes.items()):
    print(name, recent_volume(series, end=20, width=10))
```
