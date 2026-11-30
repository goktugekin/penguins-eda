import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from main import MEASUREMENTS, clean_data, clean_with_audit, within_species_correlations


ROOT = Path(__file__).resolve().parents[1]
REPORTS = {
    "penguins_clean.csv",
    "measurement_summary.csv",
    "species_summary.csv",
    "island_by_species.csv",
    "correlations.csv",
    "data_quality.json",
    "analysis_summary.md",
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
                    summary = (output / "analysis_summary.md").read_text(encoding="utf-8")
                    self.assertIn("Analize alınan kayıt: 342", summary)
                    self.assertIn("Pearson r = **0.871**", summary)
                    self.assertIn("Tür içi Pearson r", summary)
                    self.assertEqual(quality["excluded_by_reason"]["missing_or_non_numeric_measurement"], 2)
                    self.assertEqual(len(quality["excluded_row_details"]), quality["excluded_rows"])


class CustomInputTests(unittest.TestCase):
    def test_custom_csv_generates_reports_for_additional_species(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "my penguins.csv"
            columns = ["species", "island", "sex", *MEASUREMENTS]
            pd.DataFrame([
                ["Other|<test>", "Island", "unknown", 30, 15, 190, 3200],
                ["Adelie", "Island", "female", 35, 18, 200, 3500],
            ], columns=columns).to_csv(source, index=False, encoding="utf-8-sig")
            out = Path(tmp) / "custom-output"
            result = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--input", str(source),
                 "--output-dir", str(out)], capture_output=True, text=True, timeout=60
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual({file.name for file in out.iterdir()}, REPORTS | PLOTS)
            clean = pd.read_csv(out / "penguins_clean.csv")
            self.assertEqual(clean["species"].tolist(), ["Other|<test>", "Adelie"])
            summary = (out / "analysis_summary.md").read_text(encoding="utf-8")
            self.assertIn("Other&#124;&#60;test&#62;", summary)
            self.assertNotIn("Other|<test>", summary)

    def test_invalid_csv_fails_without_writing_reports(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                ("missing.csv", None, "CSV okunamadı"),
                ("columns.csv", "species,island\nAdelie,Island\n", "eksik sütunlar"),
                ("empty.csv", "species,island,sex," + ",".join(MEASUREMENTS) + "\n",
                 "geçerli gözlem yok"),
            ]
            for name, content, expected in cases:
                with self.subTest(name=name):
                    source = root / name
                    if content is not None:
                        source.write_text(content, encoding="utf-8")
                    out = root / "must-not-exist"
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "main.py"), "--input", str(source),
                         "--output-dir", str(out)], capture_output=True, text=True, timeout=60
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn(expected, result.stderr)
                    self.assertFalse(out.exists())

    def test_custom_csv_requires_separate_output_and_cannot_overwrite_input(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "penguins_clean.csv"
            source.write_text("private input\n", encoding="utf-8")
            for flags, expected in (([], "--output-dir belirtmelisin"),
                                    (["--output-dir", tmp], "aynı olamaz")):
                with self.subTest(flags=flags):
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "main.py"), "--input", str(source), *flags],
                        capture_output=True, text=True, timeout=60
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(expected, result.stderr)
                    self.assertEqual(source.read_text(encoding="utf-8"), "private input\n")


class AuditTests(unittest.TestCase):
    def test_audit_preserves_input_row_order_and_reports_multiple_reasons(self):
        row = {"species": "Adelie", "island": "Island", "sex": "unknown",
               **{column: 20 for column in MEASUREMENTS}}
        raw = pd.DataFrame([
            row,
            {**row, "species": " ", "bill_length_mm": "invalid", "body_mass_g": -1},
            {**row, "island": "", "flipper_length_mm": float("inf")},
        ], index=[7, 7, 9])
        cleaned, audit = clean_with_audit(raw)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(audit["excluded_by_reason"], {
            "missing_or_non_numeric_measurement": 1,
            "infinite_measurement": 1,
            "non_positive_measurement": 1,
            "missing_species": 1,
            "missing_island": 1,
        })
        self.assertEqual(audit["excluded_row_details"], [
            {"data_row": 2, "reasons": ["missing_or_non_numeric_measurement",
                                       "non_positive_measurement", "missing_species"]},
            {"data_row": 3, "reasons": ["infinite_measurement", "missing_island"]},
        ])


class ValidateOnlyTests(unittest.TestCase):
    def test_custom_input_reports_quality_to_stdout_without_writing(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "input.csv"
            cols = ["species", "island", "sex", *MEASUREMENTS]
            for measurement, expected_code in ((20, 0), (-1, 2)):
                with self.subTest(measurement=measurement):
                    pd.DataFrame(
                        [["Adelie", "Island", "", measurement, 20, 200, 3500]],
                        columns=cols,
                    ).to_csv(path, index=False)
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "main.py"), "--input", str(path),
                         "--validate-only"], cwd=tmp, capture_output=True, text=True, timeout=60
                    )
                    self.assertEqual(result.returncode, expected_code, result.stderr)
                    quality = json.loads(result.stdout)
                    self.assertEqual(quality["clean_rows"], int(expected_code == 0))
                    self.assertEqual(quality["excluded_by_reason"]["non_positive_measurement"],
                                     int(expected_code != 0))
                    self.assertEqual({entry.name for entry in root.iterdir()}, {"input.csv"})


class ManifestTests(unittest.TestCase):
    def test_manifest_hashes_only_files_generated_this_run(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            out.mkdir()
            stale = out / "species_counts.png"
            stale.write_bytes(b"leftover")
            result = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--no-plots", "--manifest",
                 "--output-dir", str(out)], capture_output=True, text=True, timeout=60
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((out / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["options"], {
                "no_plots": True, "delimiter": "comma", "decimal": "dot",
            })
            source = ROOT / "data" / "penguins.csv"
            self.assertEqual(manifest["input_sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(set(manifest["output_sha256"]), REPORTS)
            for name, expected in manifest["output_sha256"].items():
                self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), expected)
            self.assertEqual(stale.read_bytes(), b"leftover")
            self.assertNotIn(str(out), json.dumps(manifest))


    def test_manifest_verification_detects_changed_missing_and_unsafe_entries(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            cli = [sys.executable, str(ROOT / "main.py")]
            made = subprocess.run(
                cli + ["--no-plots", "--manifest", "--output-dir", str(out)],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(made.returncode, 0, made.stderr)
            manifest = out / "run_manifest.json"
            command = cli + ["--verify-manifest", str(manifest)]
            good = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertIn("7 çıktı dosyası doğrulandı.", good.stdout)

            (out / "analysis_summary.md").write_text("changed", encoding="utf-8")
            (out / "correlations.csv").unlink()
            bad = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(bad.returncode, 2)
            self.assertIn("Değişmiş çıktı: analysis_summary.md", bad.stderr)
            self.assertIn("Eksik veya normal dosya değil: correlations.csv", bad.stderr)
            self.assertEqual((out / "analysis_summary.md").read_text(encoding="utf-8"), "changed")
            self.assertFalse((out / "correlations.csv").exists())

            malformed = json.loads(manifest.read_text(encoding="utf-8"))
            malformed["output_sha256"]["../outside.txt"] = "0" * 64
            manifest.write_text(json.dumps(malformed), encoding="utf-8")
            bad_manifest = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(bad_manifest.returncode, 2)
            self.assertIn("beklenmeyen veya eksik çıktı adları", bad_manifest.stderr)


class OutputProtectionTests(unittest.TestCase):
    def test_explicit_output_is_preserved_unless_overwrite_is_set(self):
        with TemporaryDirectory() as tmp:
            destination = Path(tmp)
            saved = destination / "data_quality.json"
            saved.write_text("previous report", encoding="utf-8")
            command = [sys.executable, str(ROOT / "main.py"), "--no-plots",
                       "--output-dir", str(destination)]
            blocked = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(blocked.returncode, 2)
            self.assertIn("--overwrite", blocked.stderr)
            self.assertEqual(saved.read_text(encoding="utf-8"), "previous report")
            self.assertEqual(list(destination.iterdir()), [saved])

            directory = destination / "correlations.csv"
            directory.mkdir()
            wrong_type = subprocess.run(command + ["--overwrite"], capture_output=True,
                                        text=True, timeout=60)
            self.assertEqual(wrong_type.returncode, 2)
            self.assertIn("normal dosya değil: correlations.csv", wrong_type.stderr)
            self.assertEqual(saved.read_text(encoding="utf-8"), "previous report")
            directory.rmdir()

            permitted = subprocess.run(command + ["--overwrite"], capture_output=True,
                                       text=True, timeout=60)
            self.assertEqual(permitted.returncode, 0, permitted.stderr)
            self.assertEqual(json.loads(saved.read_text(encoding="utf-8"))["clean_rows"], 342)


class SpeciesCorrelationTests(unittest.TestCase):
    def test_group_correlation_is_not_reported_for_sparse_or_constant_groups(self):
        data = pd.DataFrame({
            "species": ["A", "A", "A", "B", "B", "C", "C", "C"],
            "flipper_length_mm": [1, 2, 3, 1, 2, 5, 5, 5],
            "body_mass_g": [3, 2, 1, 2, 1, 1, 2, 3],
        })
        rows = within_species_correlations(data)
        self.assertEqual([(name, n) for name, n, _ in rows],
                         [("A", 3), ("B", 2), ("C", 3)])
        self.assertAlmostEqual(rows[0][2], -1.0)
        self.assertTrue(pd.isna(rows[1][2]))
        self.assertTrue(pd.isna(rows[2][2]))


class CsvDialectTests(unittest.TestCase):
    def test_semicolon_and_decimal_comma_preserve_good_rows_next_to_bad_values(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "excel.csv"
            source.write_text(
                "species;island;sex;bill_length_mm;bill_depth_mm;flipper_length_mm;body_mass_g\n"
                "Adelie;Island;female;31,2;17,1;190;3500\n"
                "Adelie;Island;female;bozuk;18,5;193;3600\n",
                encoding="utf-8",
            )
            out = Path(tmp) / "report"
            result = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--input", str(source),
                 "--delimiter", "semicolon", "--decimal", "comma", "--output-dir", str(out),
                 "--no-plots", "--manifest"], capture_output=True, text=True, timeout=60
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            clean = pd.read_csv(out / "penguins_clean.csv")
            self.assertEqual(clean["bill_length_mm"].tolist(), [31.2])
            quality = json.loads((out / "data_quality.json").read_text(encoding="utf-8"))
            self.assertEqual(quality["excluded_rows"], 1)
            manifest = json.loads((out / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["options"]["decimal"], "comma")
            self.assertEqual(manifest["options"]["delimiter"], "semicolon")
