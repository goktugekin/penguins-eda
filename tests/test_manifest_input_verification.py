from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from main import main


class ManifestInputVerificationTests(unittest.TestCase):
    def test_verifies_the_original_input_and_rejects_changed_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.csv"
            source.write_bytes(
                b"species,island,sex,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g\n"
                b"Adelie,Torgersen,male,39.1,18.7,181,3750\n"
            )
            output = root / "output"
            with redirect_stdout(io.StringIO()):
                main(["--input", str(source), "--output-dir", str(output),
                      "--manifest", "--no-plots"])

            verify = ["--verify-manifest", str(output / "run_manifest.json")]
            verify_input = ["--verify-input", str(source)]
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                main(verify + verify_input)
            self.assertIn("Girdi dosyası doğrulandı.", stdout.getvalue())

            source.write_bytes(source.read_bytes().replace(b"3750", b"3850"))
            with redirect_stdout(io.StringIO()):
                main(verify)
            stderr = io.StringIO()
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main(verify + verify_input)
            self.assertEqual(error.exception.code, 2)
            self.assertIn("Değişmiş girdi", stderr.getvalue())

    def test_manifest_verification_rejects_analysis_options(self):
        for options in (("--delimiter", "tab"), ("--decimal", "comma"),
                        ("--input", "input.csv"), ("--no-plots",)):
            with self.subTest(options=options):
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    main(["--verify-manifest", "run_manifest.json", *options])

                self.assertEqual(error.exception.code, 2)
                self.assertIn("--verify-manifest yalnız başına veya --verify-input",
                              stderr.getvalue())
