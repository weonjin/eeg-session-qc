import csv
import math
import tempfile
import unittest
from pathlib import Path

from eeg_session_qc import analyze_csv


class AnalyzeCsvTests(unittest.TestCase):
    def write_csv(self, rows):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return handle.name

    def test_good_and_flat_channels(self):
        rows = [
            {"time": i / 250, "Cz": 10 * math.sin(i / 10), "Pz": 0.0}
            for i in range(250)
        ]
        report = analyze_csv(self.write_csv(rows), 250)
        self.assertEqual(report.duration_seconds, 1.0)
        by_name = {channel.name: channel for channel in report.channels}
        self.assertEqual(by_name["Cz"].quality, "good")
        self.assertEqual(by_name["Pz"].quality, "bad")

    def test_rejects_bad_sampling_rate(self):
        path = self.write_csv([{"Cz": 1.0}, {"Cz": 2.0}])
        with self.assertRaises(ValueError):
            analyze_csv(path, 0)


if __name__ == "__main__":
    unittest.main()
