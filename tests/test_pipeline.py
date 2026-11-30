import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from main import MEASUREMENTS, clean_data


ROOT = Path(__file__).resolve().parents[1]
REPORTS = {
    "penguins_clean.csv",
    "measurement_summary.csv",
    "species_summary.csv",
    "island_by_species.csv",
    "correlations.csv",
    "data_quality.json",
}
PLOTS = {
    "species_counts.png",
    "flipper_vs_mass.png",
    "measurement_distributions.png",
    "correlations.png",
}


class CleaningTests(unittest.TestCase):
    def test_keeps_unknown_sex_and_excludes_invalid_measurements(self):
        row = {
            "species": " Adelie ",
            "island": " Torgersen ",
            "sex": " ",
            **{column: 20 for column in MEASUREMENTS},
        }
        raw = pd.DataFrame([
            row,
            {**row, "bill_length_mm": "invalid"},
            {**row, "body_mass_g": float("inf")},
            {**row, "flipper_length_mm": 0},
            {**row, "island": " "},
        ])
        original = raw.copy(deep=True)

        clean = clean_data(raw)

        self.assertEqual(clean.index.tolist(), [0])
        self.assertEqual(clean.loc[0, ["species", "island", "sex"]].tolist(),
                         ["Adelie", "Torgersen", "unknown"])
        pd.testing.assert_frame_equal(raw, original)


class ReportTests(unittest.TestCase):
    def test_cli_writes_isolated_reports_with_optional_plots(self):
        with TemporaryDirectory() as tmp:
            for no_plots in (False, True):
                with self.subTest(no_plots=no_plots):
                    relative_output = Path("nested") / ("tables" if no_plots else "full")
                    args = [sys.executable, str(ROOT / "main.py"),
                            "--output-dir", str(relative_output)]
                    if no_plots:
                        args.append("--no-plots")
                    result = subprocess.run(
                        args, cwd=tmp, capture_output=True, text=True, timeout=60
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    output = Path(tmp) / relative_output
                    self.assertEqual(
                        {file.name for file in output.iterdir()},
                        REPORTS if no_plots else REPORTS | PLOTS,
                    )
                    quality = json.loads((output / "data_quality.json").read_text(encoding="utf-8"))
                    self.assertEqual((quality["raw_rows"], quality["clean_rows"],
                                      quality["retained_unknown_sex"]), (344, 342, 9))
                    self.assertEqual(len(pd.read_csv(output / "penguins_clean.csv")), 342)
