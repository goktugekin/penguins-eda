import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from main import main


class CsvColumnCountTests(unittest.TestCase):
    def test_rejects_an_extra_field_in_the_first_data_row(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            source.write_text(
                "species,island,sex,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g\n"
                "extra,Adelie,Torgersen,male,39.1,18.7,181,3750\n",
                encoding="utf-8",
            )
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main(["--input", str(source), "--validate-only"])

            self.assertEqual(error.exception.code, 2)
            self.assertIn("başlıkta belirtilenden fazla alan", stderr.getvalue())
