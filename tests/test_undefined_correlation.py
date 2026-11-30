import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from main import main


class UndefinedCorrelationTests(unittest.TestCase):
    def test_cli_explains_undefined_correlation_for_one_observation(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            source.write_text(
                "species,island,sex,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g\n"
                "Adelie,Torgersen,male,39.1,18.7,181,3750\n",
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                main(["--input", str(source), "--output-dir", directory, "--no-plots"])

            self.assertIn("korelasyonu: hesaplanamadı", stdout.getvalue())
