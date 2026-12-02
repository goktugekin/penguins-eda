"""Palmer Penguins ölçümlerini temizle, özetle ve görselleştir."""

import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
MEASUREMENTS = {
    "bill_length_mm": "Gaga uzunluğu (mm)",
    "bill_depth_mm": "Gaga derinliği (mm)",
    "flipper_length_mm": "Yüzgeç uzunluğu (mm)",
    "body_mass_g": "Vücut kütlesi (g)",
}
FALLBACK_COLOR = "#64748B"
COLORS = {"Adelie": "#12677B", "Chinstrap": "#A34331", "Gentoo": "#5F4690"}


def clean_data(raw):
    return clean_with_audit(raw)[0]


def read_penguin_csv(stream, separator):
    # Pandas renames duplicate headers when treating the first row as a header.
    header = pd.read_csv(
        stream, sep=separator, header=None, nrows=1, dtype=str, keep_default_na=False
    )
    duplicates = [
        name for name, count in Counter(header.iloc[0]).items() if name and count > 1
    ]
    if duplicates:
        raise ValueError("CSV'de tekrar eden sütun adları: " + ", ".join(map(repr, duplicates)))
    stream.seek(0)
    return pd.read_csv(stream, sep=separator)


def clean_with_audit(raw, decimal_mark="."):
    data = raw.copy()
    for column in ("species", "island", "sex"):
        data[column] = data[column].astype("string").str.strip().replace("", pd.NA)
    data["sex"] = data["sex"].str.lower().fillna("unknown")
    columns = list(MEASUREMENTS)
    measurements = data[columns]
    if decimal_mark == ",":
        measurements = measurements.apply(
            lambda column: column.astype("string").str.replace(",", ".", regex=False)
        )
    data[columns] = measurements.apply(pd.to_numeric, errors="coerce")
    values = data[columns].to_numpy(dtype=float, na_value=np.nan)
    finite = np.isfinite(values)
    reasons = {
        "missing_or_non_numeric_measurement": np.isnan(values).any(axis=1),
        "infinite_measurement": np.isinf(values).any(axis=1),
        "non_positive_measurement": (finite & (values <= 0)).any(axis=1),
        "missing_species": data["species"].isna().to_numpy(dtype=bool),
        "missing_island": data["island"].isna().to_numpy(dtype=bool),
    }
    rejected = np.logical_or.reduce(list(reasons.values()))
    audit = {
        "excluded_by_reason": {name: int(mask.sum()) for name, mask in reasons.items()},
        "excluded_row_details": [
            {"data_row": int(index) + 1,
             "reasons": [name for name, mask in reasons.items() if mask[index]]}
            for index in np.flatnonzero(rejected)
        ],
    }
    return data.loc[~rejected].copy(), audit


def save_figure(fig, path):
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_figures(data, correlations, destination):
    style = {
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.labelcolor": "#263449",
        "text.color": "#182638",
    }
    with plt.rc_context(style):
        fig, ax = plt.subplots(figsize=(7, 4.3), layout="constrained")
        species_counts = data["species"].value_counts().sort_index()
        bars = ax.bar(species_counts.index, species_counts, color=[
            COLORS.get(name, FALLBACK_COLOR) for name in species_counts.index
        ], width=0.58)
        ax.bar_label(bars, padding=4)
        ax.set_ylim(0, species_counts.max() * 1.17)
        ax.set(title="Türlere göre gözlem sayısı", ylabel="Gözlem sayısı")
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.2)
        save_figure(fig, destination / "species_counts.png")

        fig, ax = plt.subplots(figsize=(7, 4.8), layout="constrained")
        for name, group in data.groupby("species", sort=True):
            ax.scatter(group["flipper_length_mm"], group["body_mass_g"],
                       label=name, color=COLORS.get(name, FALLBACK_COLOR), alpha=0.68, s=24)
        ax.set(title="Yüzgeç uzunluğu ve vücut kütlesi",
               xlabel=MEASUREMENTS["flipper_length_mm"],
               ylabel=MEASUREMENTS["body_mass_g"])
        ax.legend(title="Tür", frameon=False)
        ax.set_axisbelow(True)
        ax.grid(alpha=0.2)
        save_figure(fig, destination / "flipper_vs_mass.png")

        fig, axes = plt.subplots(2, 2, figsize=(8, 6), layout="constrained")
        fig.suptitle("Fiziksel ölçümlerin dağılımı", fontweight="bold")
        for ax, (column, label) in zip(axes.flat, MEASUREMENTS.items()):
            ax.hist(data[column], bins=16, color="#12677B", edgecolor="white")
            ax.set(xlabel=label, ylabel="Gözlem sayısı")
            ax.set_axisbelow(True)
            ax.grid(axis="y", alpha=0.2)
        save_figure(fig, destination / "measurement_distributions.png")

        fig, ax = plt.subplots(figsize=(7.8, 5.2), layout="constrained")
        image = ax.imshow(correlations, cmap="RdBu_r", vmin=-1, vmax=1)
        short_names = ["Gaga uzunluğu", "Gaga derinliği", "Yüzgeç uzunluğu", "Vücut kütlesi"]
        ax.set_xticks(range(len(short_names)), short_names, rotation=32, ha="right")
        ax.set_yticks(range(len(short_names)), short_names)
        for (row, col), value in np.ndenumerate(correlations.to_numpy()):
            color = "white" if abs(value) > 0.62 else "#182638"
            label = f"{value:.2f}" if np.isfinite(value) else "—"
            ax.text(col, row, label, ha="center", va="center", color=color)
        ax.set_title("Fiziksel ölçümler arasında Pearson korelasyonu")
        fig.colorbar(image, ax=ax, shrink=0.84, label="Pearson r")
        save_figure(fig, destination / "correlations.png")


def markdown_cell(value):
    text = " ".join(str(value).split())
    special = set("\\|`*_<>&[]()~")
    return "".join(f"&#{ord(char)};" if char in special else char for char in text)


def within_species_correlations(data):
    pairs = []
    for name, group in data.groupby("species", sort=True):
        x = group["flipper_length_mm"]
        y = group["body_mass_g"]
        count = len(group)
        coefficient = float("nan")
        if count >= 3 and x.nunique() > 1 and y.nunique() > 1:
            coefficient = x.corr(y)
        pairs.append((name, count, coefficient))
    return pairs


def write_summary(destination, quality, species, correlations, data):
    lines = [
        "# Palmer Penguins analiz özeti",
        "",
        "## Veri kalitesi",
        "",
        f"- Ham kayıt: {quality['raw_rows']}",
        f"- Analize alınan kayıt: {quality['clean_rows']}",
        f"- Elenen kayıt: {quality['excluded_rows']}",
        f"- Cinsiyeti bilinmeyen ve korunan kayıt: {quality['retained_unknown_sex']}",
        "- Ayrıntılar: [veri kalitesi raporu](data_quality.json).",
        "",
        "## Türlere göre ölçümler",
        "",
        "| Tür | Kayıt | Ort. kütle (g) | Ort. yüzgeç (mm) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, row in species.iterrows():
        lines.append(
            f"| {markdown_cell(name)} | {int(row['observations'])} | "
            f"{row['mean_body_mass_g']:.1f} | {row['mean_flipper_length_mm']:.1f} |"
        )
    coefficient = correlations.loc["flipper_length_mm", "body_mass_g"]
    summary = (
        f"Tüm türler birlikte: yüzgeç uzunluğu ile kütle arasındaki Pearson r = **{coefficient:.3f}**."
        if np.isfinite(coefficient)
        else "Yüzgeç uzunluğu ile kütle arasındaki korelasyon bu veride hesaplanamadı."
    )
    lines.extend([
        "", "## Korelasyon", "", summary, "",
        "| Tür | Kayıt | Tür içi Pearson r |",
        "| --- | ---: | ---: |",
    ])
    for name, count, coefficient in within_species_correlations(data):
        display = f"{coefficient:.3f}" if np.isfinite(coefficient) else "Hesaplanamadı"
        lines.append(f"| {markdown_cell(name)} | {count} | {display} |")
    lines.extend([
        "", "Tür içi katsayılar en az üç kayıt ve her iki ölçümde değişkenlik gerektirir.",
        "Genel katsayı türlerin birbirinden farklı ölçüm dağılımlarını da yansıtabilir.",
        "Bu değerler nedensellik göstermez.", "",
    ])
    (destination / "analysis_summary.md").write_text("\n".join(lines), encoding="utf-8")


def run_output_names(no_plots):
    output_names = (
        "penguins_clean.csv", "measurement_summary.csv", "species_summary.csv",
        "island_by_species.csv", "correlations.csv", "data_quality.json",
        "analysis_summary.md",
    )
    if not no_plots:
        output_names += ("species_counts.png", "flipper_vs_mass.png",
                         "measurement_distributions.png", "correlations.png")
    return output_names


def valid_sha256(digest):
    return (
        isinstance(digest, str) and len(digest) == 64
        and all(char in "0123456789abcdef" for char in digest)
    )


def verify_manifest(path, input_path=None):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Manifest bir JSON nesnesi olmalı.")
    options = manifest.get("options")
    digests = manifest.get("output_sha256")
    if not isinstance(options, dict) or type(options.get("no_plots")) is not bool:
        raise ValueError("Manifestte geçerli grafik seçeneği yok.")
    if not isinstance(digests, dict) or set(digests) != set(run_output_names(options["no_plots"])):
        raise ValueError("Manifestte beklenmeyen veya eksik çıktı adları var.")
    if not all(valid_sha256(digest) for digest in digests.values()):
        raise ValueError("Manifestte geçersiz bir SHA-256 özeti var.")
    problems = []
    if input_path is not None:
        expected_input = manifest.get("input_sha256")
        if not valid_sha256(expected_input):
            raise ValueError("Manifestte geçerli bir girdi SHA-256 özeti yok.")
        try:
            with input_path.open("rb") as stream:
                actual_input = hashlib.file_digest(stream, "sha256").hexdigest()
        except OSError as exc:
            problems.append(f"Girdi dosyası okunamadı: {input_path} ({exc})")
        else:
            if actual_input != expected_input:
                problems.append(f"Değişmiş girdi: {input_path}")
    for name, expected in digests.items():
        artifact = path.parent / name
        if artifact.is_symlink() or not artifact.is_file():
            problems.append(f"Eksik veya normal dosya değil: {name}")
            continue
        try:
            with artifact.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
        except OSError:
            problems.append(f"Okunamadı: {name}")
            continue
        if actual != expected:
            problems.append(f"Değişmiş çıktı: {name}")
    return len(digests), problems


def write_manifest(destination, source_hash, output_names, options):
    files = {}
    for name in output_names:
        with (destination / name).open("rb") as artifact:
            files[name] = hashlib.file_digest(artifact, "sha256").hexdigest()
    manifest = {
        "input_sha256": source_hash,
        "options": options,
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "output_sha256": files,
    }
    (destination / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path,
        help="Palmer Penguins sütunlarını içeren yerel UTF-8 CSV dosyası.",
    )
    parser.add_argument(
        "--output-dir", type=Path,
        help="Çıktı klasörü (örnek veri için varsayılan: results/).",
    )
    parser.add_argument(
        "--no-plots", action="store_true",
        help="PNG üretmeden yalnızca CSV, JSON ve Markdown raporlarını yaz.",
    )
    parser.add_argument(
        "--validate-only", action="store_true",
        help="Dosya yazmadan veri kalitesi raporunu stdout’a JSON olarak ver.",
    )
    parser.add_argument(
        "--manifest", action="store_true",
        help="Girdi ve çıktı dosyalarının SHA-256 özetlerini yaz.",
    )
    parser.add_argument(
        "--verify-manifest", type=Path,
        help="Bir analiz manifestine göre mevcut çıktı dosyalarını doğrula.",
    )
    parser.add_argument(
        "--verify-input", type=Path,
        help="--verify-manifest ile özgün CSV dosyasının SHA-256 özetini de doğrula.",
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Seçilen çıktı klasöründeki mevcut analiz dosyalarını değiştir.",
    )
    parser.add_argument(
        "--delimiter", choices=("comma", "semicolon", "tab"),
        help="Özel girdi dosyasındaki sütun ayırıcı (varsayılan: comma).",
    )
    parser.add_argument(
        "--decimal", choices=("dot", "comma"),
        help="Özel girdi dosyasındaki ondalık işareti (varsayılan: dot).",
    )
    args = parser.parse_args(argv)
    if args.verify_input is not None and args.verify_manifest is None:
        parser.error("--verify-input için --verify-manifest belirtmelisin.")

    if args.verify_manifest is not None:
        if (
            args.input is not None or args.output_dir is not None
            or args.delimiter is not None or args.decimal is not None
            or args.no_plots or args.validate_only or args.manifest or args.overwrite
        ):
            parser.error("--verify-manifest yalnız başına veya --verify-input ile kullanılmalı.")
        try:
            count, problems = verify_manifest(args.verify_manifest, args.verify_input)
        except (OSError, ValueError) as exc:
            parser.error(f"Manifest okunamadı: {exc}")
        if problems:
            parser.error("\n".join(problems))
        print(f"{count} çıktı dosyası doğrulandı.")
        if args.verify_input is not None:
            print("Girdi dosyası doğrulandı.")
        return

    if (args.delimiter is not None or args.decimal is not None) and args.input is None:
        parser.error("--delimiter ve --decimal için --input belirtmelisin.")
    delimiter_name = args.delimiter or "comma"
    decimal_name = args.decimal or "dot"
    separator = {"comma": ",", "semicolon": ";", "tab": "\t"}[delimiter_name]
    decimal_mark = "," if decimal_name == "comma" else "."

    if args.overwrite and args.output_dir is None:
        parser.error("--overwrite için --output-dir belirtmelisin.")
    if args.validate_only and (args.output_dir is not None or args.no_plots or args.manifest):
        parser.error("--validate-only, --output-dir, --no-plots veya --manifest ile kullanılamaz.")
    if args.input is not None and args.output_dir is None and not args.validate_only:
        parser.error("--input kullanırken --output-dir belirtmelisin.")
    source = args.input if args.input is not None else ROOT / "data" / "penguins.csv"
    out = args.output_dir if args.output_dir is not None else ROOT / "results"
    # A previous report may itself be used as input; never overwrite it.
    output_names = run_output_names(args.no_plots)
    destinations = output_names + (("run_manifest.json",) if args.manifest else ())
    if not args.validate_only and any(
        (out / name).resolve() == source.resolve() for name in destinations
    ):
        parser.error("Girdi dosyası bir çıktı dosyasıyla aynı olamaz.")
    try:
        if args.manifest:
            source_bytes = source.read_bytes()
            source_hash = hashlib.sha256(source_bytes).hexdigest()
            with io.TextIOWrapper(io.BytesIO(source_bytes), encoding="utf-8-sig", newline="") as stream:
                raw = read_penguin_csv(stream, separator)
        else:
            with source.open(encoding="utf-8-sig", newline="") as stream:
                raw = read_penguin_csv(stream, separator)
    except (OSError, ValueError) as exc:
        parser.error(f"CSV okunamadı: {source} ({exc})")
    if len(raw.index) and not isinstance(raw.index, pd.RangeIndex):
        parser.error("CSV satırlarında başlıkta belirtilenden fazla alan var.")
    required = ("species", "island", "sex", *MEASUREMENTS)
    missing_columns = [column for column in required if column not in raw.columns]
    if missing_columns:
        parser.error("CSV'de eksik sütunlar: " + ", ".join(missing_columns))
    data, audit = clean_with_audit(raw, decimal_mark)
    missing = {
        "raw_rows": len(raw),
        "clean_rows": len(data),
        "excluded_rows": len(raw) - len(data),
        "raw_missing_by_column": raw.isna().sum().to_dict(),
        "raw_exact_duplicates": int(raw.duplicated().sum()),
        "retained_unknown_sex": int(data["sex"].eq("unknown").sum()),
        **audit,
    }
    if args.validate_only:
        print(json.dumps(missing, indent=2, ensure_ascii=False))
        if data.empty:
            raise SystemExit(2)
        return
    if data.empty:
        parser.error("CSV'de analiz edilebilecek geçerli gözlem yok.")
    measurements = data[list(MEASUREMENTS)]
    correlations = measurements.corr(method="pearson")
    by_species = data.groupby("species").agg(
        observations=("species", "size"),
        mean_body_mass_g=("body_mass_g", "mean"),
        mean_flipper_length_mm=("flipper_length_mm", "mean"),
        mean_bill_length_mm=("bill_length_mm", "mean"),
        mean_bill_depth_mm=("bill_depth_mm", "mean"),
    )
    if out.exists() and not out.is_dir():
        parser.error(f"Çıktı konumu bir klasör değil: {out}")
    blocked = [name for name in destinations if (out / name).is_symlink()
               or ((out / name).exists() and not (out / name).is_file())]
    if blocked:
        parser.error("Bu çıktılar normal dosya değil: " + ", ".join(blocked))
    if args.output_dir is not None and not args.overwrite:
        existing = [name for name in destinations if (out / name).exists()]
        if existing:
            parser.error("Mevcut çıktılar korunuyor: " + ", ".join(existing)
                         + ". Üzerine yazmak için --overwrite ekle.")
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        parser.error(f"Çıktı klasörü oluşturulamadı: {exc}")
    try:
        with TemporaryDirectory(prefix=".penguins-", dir=out) as directory:
            staging = Path(directory)
            data.to_csv(staging / "penguins_clean.csv", index=False)
            measurements.describe().T.to_csv(staging / "measurement_summary.csv", index_label="measurement")
            by_species.round(3).to_csv(staging / "species_summary.csv")
            pd.crosstab(data["island"], data["species"]).to_csv(staging / "island_by_species.csv")
            correlations.round(4).to_csv(staging / "correlations.csv", index_label="measurement")
            (staging / "data_quality.json").write_text(
                json.dumps(missing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            write_summary(staging, missing, by_species, correlations, data)
            if not args.no_plots:
                make_figures(data, correlations, staging)
            if args.manifest:
                write_manifest(staging, source_hash, output_names, {
                    "no_plots": args.no_plots,
                    "delimiter": delimiter_name,
                    "decimal": decimal_name,
                })
            if args.output_dir is not None and not args.overwrite:
                existing = [name for name in destinations
                            if (out / name).exists() or (out / name).is_symlink()]
                if existing:
                    parser.error("Mevcut çıktılar korunuyor: " + ", ".join(existing)
                                 + ". Üzerine yazmak için --overwrite ekle.")
            for name in destinations:
                (staging / name).replace(out / name)
    except OSError as exc:
        parser.error(f"Analiz çıktıları yazılamadı: {exc}")
    print(f"Gözlem sayısı: {len(raw)} ham, {len(data)} temiz")
    print(f"Cinsiyeti bilinmeyen ve korunan gözlem: {missing['retained_unknown_sex']}")
    coefficient = correlations.loc["flipper_length_mm", "body_mass_g"]
    display = f"{coefficient:.3f}" if np.isfinite(coefficient) else "hesaplanamadı"
    print(f"Yüzgeç uzunluğu ve vücut kütlesi korelasyonu: {display}")


if __name__ == "__main__":
    main()
