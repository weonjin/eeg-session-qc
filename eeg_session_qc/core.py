"""Core analysis for EEG session quality control.

The input is a CSV file with one column per EEG channel. An optional
timestamp/time column is ignored. Values are assumed to be microvolts
unless the caller says otherwise; the statistics themselves are unit
agnostic.
"""

from __future__ import annotations

import csv
import math
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

TIME_COLUMNS = {"time", "timestamp", "t", "seconds", "second", "sample", "index"}


@dataclass
class ChannelStats:
    name: str
    samples: int
    mean: float
    std: float
    rms: float
    minimum: float
    maximum: float
    peak_to_peak: float
    flat_fraction: float
    clipped_fraction: float
    outlier_fraction: float
    drift_per_minute: float
    quality: str
    issues: list[str]


@dataclass
class SessionReport:
    file: str
    sampling_rate_hz: float
    duration_seconds: float
    channels: list[ChannelStats]

    def to_dict(self) -> dict:
        return asdict(self)


def _read_columns(path: Path) -> dict[str, list[float]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row")
        names = [name for name in reader.fieldnames if name and name.strip().lower() not in TIME_COLUMNS]
        if not names:
            raise ValueError("CSV file has no EEG channel columns")
        columns: dict[str, list[float]] = {name: [] for name in names}
        for row_number, row in enumerate(reader, start=2):
            for name in names:
                raw = (row.get(name) or "").strip()
                if not raw:
                    continue
                try:
                    value = float(raw)
                except ValueError as exc:
                    raise ValueError(f"Non-numeric value {raw!r} in column {name!r}, row {row_number}") from exc
                if math.isfinite(value):
                    columns[name].append(value)
    empty = [name for name, values in columns.items() if len(values) < 2]
    if empty:
        raise ValueError(f"Channel columns need at least two samples: {', '.join(empty)}")
    return columns


def _linear_slope(values: list[float]) -> float:
    n = len(values)
    mean_x = (n - 1) / 2
    mean_y = statistics.fmean(values)
    denominator = sum((i - mean_x) ** 2 for i in range(n))
    if denominator == 0:
        return 0.0
    return sum((i - mean_x) * (value - mean_y) for i, value in enumerate(values)) / denominator


def _channel_stats(name: str, values: list[float], sampling_rate_hz: float) -> ChannelStats:
    mean = statistics.fmean(values)
    std = statistics.pstdev(values)
    rms = math.sqrt(statistics.fmean([value * value for value in values]))
    minimum = min(values)
    maximum = max(values)
    peak_to_peak = maximum - minimum

    flat = sum(1 for a, b in zip(values, values[1:]) if a == b)
    flat_fraction = flat / max(1, len(values) - 1)

    # Values sitting exactly on the observed rails suggest amplifier clipping.
    clipped = sum(1 for value in values if value in (minimum, maximum))
    clipped_fraction = clipped / len(values) if peak_to_peak > 0 else 1.0

    if std > 0:
        outliers = sum(1 for value in values if abs(value - mean) > 5 * std)
    else:
        outliers = 0
    outlier_fraction = outliers / len(values)

    drift_per_minute = _linear_slope(values) * sampling_rate_hz * 60

    issues: list[str] = []
    if std == 0 or flat_fraction > 0.20:
        issues.append("flat or disconnected channel")
    if clipped_fraction > 0.05 and peak_to_peak > 0:
        issues.append("possible clipping at amplifier rails")
    if outlier_fraction > 0.01:
        issues.append("frequent large outliers")
    if len(values) / sampling_rate_hz >= 60 and abs(drift_per_minute) > 50:
        issues.append("large baseline drift")
    if peak_to_peak > 500:
        issues.append("very large peak-to-peak amplitude")

    if any(issue.startswith("flat") for issue in issues):
        quality = "bad"
    elif issues:
        quality = "check"
    else:
        quality = "good"

    return ChannelStats(
        name=name,
        samples=len(values),
        mean=round(mean, 4),
        std=round(std, 4),
        rms=round(rms, 4),
        minimum=round(minimum, 4),
        maximum=round(maximum, 4),
        peak_to_peak=round(peak_to_peak, 4),
        flat_fraction=round(flat_fraction, 6),
        clipped_fraction=round(clipped_fraction, 6),
        outlier_fraction=round(outlier_fraction, 6),
        drift_per_minute=round(drift_per_minute, 4),
        quality=quality,
        issues=issues,
    )


def analyze_csv(path: str | Path, sampling_rate_hz: float) -> SessionReport:
    """Analyze an EEG CSV file and return per-channel quality statistics."""
    if sampling_rate_hz <= 0:
        raise ValueError("sampling_rate_hz must be positive")
    csv_path = Path(path)
    columns = _read_columns(csv_path)
    channels = [_channel_stats(name, values, sampling_rate_hz) for name, values in columns.items()]
    samples = max(channel.samples for channel in channels)
    return SessionReport(
        file=str(csv_path),
        sampling_rate_hz=sampling_rate_hz,
        duration_seconds=round(samples / sampling_rate_hz, 4),
        channels=channels,
    )


def format_text(report: SessionReport) -> str:
    lines = [
        f"File: {report.file}",
        f"Sampling rate: {report.sampling_rate_hz:g} Hz",
        f"Duration: {report.duration_seconds:g} s",
        "",
        f"{'Channel':<16} {'Quality':<8} {'RMS':>10} {'Std':>10} {'P-P':>10} {'Drift/min':>12}  Issues",
    ]
    for channel in report.channels:
        lines.append(
            f"{channel.name:<16} {channel.quality:<8} {channel.rms:>10.2f} "
            f"{channel.std:>10.2f} {channel.peak_to_peak:>10.2f} "
            f"{channel.drift_per_minute:>12.2f}  {'; '.join(channel.issues) or '-'}"
        )
    return "\n".join(lines)
