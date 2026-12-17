"""Command-line interface for eeg-session-qc."""

from __future__ import annotations

import argparse
import json
import sys

from .core import analyze_csv, format_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="eeg-session-qc",
        description="Quality-control report for a multi-channel EEG CSV recording.",
    )
    parser.add_argument("csv_file", help="CSV file with one column per EEG channel")
    parser.add_argument("--sampling-rate", type=float, required=True, help="Sampling rate in Hz")
    parser.add_argument("--json", action="store_true", help="Print the report as JSON")
    args = parser.parse_args(argv)

    try:
        report = analyze_csv(args.csv_file, args.sampling_rate)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(format_text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
