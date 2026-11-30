from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from main import main


class HeaderOnlyValidationTests(unittest.TestCase):
    def test_header_only_csv_returns_a_zero_row_report(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            source.write_text(
                "species,island,sex,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g\n",
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with redirect_stdout(stdout), self.assertRaises(SystemExit) as error:
                main(["--input", str(source), "--validate-only"])

            self.assertEqual(error.exception.code, 2)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["raw_rows"], 0)
            self.assertEqual(report["clean_rows"], 0)
            self.assertEqual(report["excluded_row_details"], [])
            self.assertEqual(list(Path(directory).iterdir()), [source])
