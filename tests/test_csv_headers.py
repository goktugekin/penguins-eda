import contextlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from main import main


class CsvHeaderTests(unittest.TestCase):
    columns = "species,island,sex,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g"
    row = "Adelie,Torgersen,male,39.1,18.7,181,3750"

    def run_csv(self, text, *args):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            path.write_text(text, encoding="utf-8-sig")
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                try:
                    main(["--input", str(path), "--validate-only", *args])
                except SystemExit as exc:
                    return exc.code, output.getvalue(), errors.getvalue()
            return 0, output.getvalue(), errors.getvalue()

    def test_duplicate_required_header_is_rejected(self):
        code, output, errors = self.run_csv(
            "\n" + self.columns + ',"species"\n' + self.row + ",Gentoo\n"
        )
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertIn("tekrar eden sütun", errors)
        self.assertIn("'species'", errors)

    def test_duplicate_extra_header_is_rejected_with_semicolon(self):
        code, _, errors = self.run_csv(
            self.columns.replace(",", ";") + ";note;note\n"
            + self.row.replace(",", ";") + ";a;b\n",
            "--delimiter", "semicolon",
        )
        self.assertEqual(code, 2)
        self.assertIn("'note'", errors)

    def test_quoted_separator_does_not_create_a_duplicate_header(self):
        code, output, _ = self.run_csv(
            '\n' + self.columns + ',"species,note"\n' + self.row + ",a\n"
        )
        self.assertEqual(code, 0)
        self.assertIn('"clean_rows": 1', output)


if __name__ == "__main__":
    unittest.main()
