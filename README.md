# eeg-session-qc

A small, dependency-free quality-control tool for multi-channel EEG
recordings exported as CSV.

It was built for a common lab problem: after a recording session —
wired or wireless, human or animal — you want a fast answer to
"which channels look usable?" before starting real analysis.

## What it checks

For every channel column in the CSV it reports:

- RMS, standard deviation, and peak-to-peak amplitude
- Flat or disconnected channels
- Possible clipping at the amplifier rails
- Frequent large outliers
- Baseline drift per minute
- A simple `good` / `check` / `bad` quality label with reasons

## Usage

```bash
python -m eeg_session_qc.cli recording.csv --sampling-rate 250
python -m eeg_session_qc.cli recording.csv --sampling-rate 250 --json
```

Input format: a header row, one column per channel, values in
microvolts. A `time`/`timestamp` column is ignored if present.

Example output:

```text
File: recording.csv
Sampling rate: 250 Hz
Duration: 3600 s

Channel          Quality         RMS        Std        P-P    Drift/min  Issues
Cz               good          12.40      12.31      88.20         0.42  -
Pz               bad            0.00       0.00       0.00         0.00  flat or disconnected channel
```

## Install

No dependencies beyond Python 3.10+.

```bash
git clone <repository-url>
cd eeg-session-qc
python -m eeg_session_qc.cli --help
```

## Tests

```bash
python -m unittest discover -s tests
```

## Roadmap

- EDF/BDF input
- Line-noise (50/60 Hz) power estimate
- Per-epoch artifact summary for long recordings
- HTML report with channel plots

## License

MIT
