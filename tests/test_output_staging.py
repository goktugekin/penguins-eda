from contextlib import redirect_stderr
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from main import main


class OutputStagingTests(unittest.TestCase):
    def test_report_generation_failure_preserves_existing_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.csv"
            source.write_text(
                "species,island,sex,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g\n"
                "Adelie,Torgersen,male,39.1,18.7,181,3750\n",
                encoding="utf-8",
            )
            output = root / "reports"
            output.mkdir()
            existing = output / "penguins_clean.csv"
            existing.write_bytes(b"previous report")
            stderr = io.StringIO()
            with (
                patch("main.write_summary", side_effect=OSError("test write failure")),
                redirect_stderr(stderr),
                self.assertRaises(SystemExit) as error,
            ):
                main(["--input", str(source), "--output-dir", str(output),
                      "--no-plots", "--overwrite"])

            self.assertEqual(error.exception.code, 2)
            self.assertIn("test write failure", stderr.getvalue())
            self.assertEqual(existing.read_bytes(), b"previous report")
            self.assertEqual(list(output.iterdir()), [existing])
