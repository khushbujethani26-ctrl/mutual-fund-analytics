"""Day 1: load all CSVs, profile them, explore the fund master, validate AMFI codes.

Put the 10 provided CSVs in data/raw/ and run: python data_ingestion.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
REPORT = ROOT / "reports" / "data_quality_summary.md"

CODE_COLUMNS = ("amfi_code", "scheme_code", "amfi_scheme_code", "code")


def normalise(name):
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def find_column(df, candidates):
    lookup = {normalise(c): c for c in df.columns}
    return next((lookup[c] for c in candidates if c in lookup), None)


def find_table(tables, keyword):
    matches = [n for n in tables if keyword in normalise(n)]
    return matches[0] if matches else None


def anomalies(df):
    notes = []
    if df.empty:
        notes.append("file has no rows")
    if df.duplicated().sum():
        notes.append(f"{df.duplicated().sum()} fully duplicated rows")
    for col in df.columns:
        series = df[col]
        if series.isna().sum():
            notes.append(f"{col}: {series.isna().sum()} missing values")
        if "date" in col.lower():
            bad = pd.to_datetime(series.dropna(), errors="coerce",
                                 dayfirst=True, format="mixed").isna().sum()
            if bad:
                notes.append(f"{col}: {bad} unreadable dates")
        if normalise(col) == "nav":
            nav = pd.to_numeric(series, errors="coerce")
            if (nav <= 0).sum():
                notes.append(f"{col}: {(nav <= 0).sum()} zero or negative values")
            if nav.isna().sum() > series.isna().sum():
                notes.append(f"{col}: non-numeric values present")
    return notes


def clean_codes(series):
    """AMFI codes as text, so 119551, '119551 ' and 119551.0 all match."""
    return series.dropna().astype(str).str.strip().str.replace(r"\.0$", "", regex=True)


def main():
    files = sorted(RAW.glob("*.csv"))
    if not files:
        raise SystemExit(f"No CSV files found in {RAW}")
    if len(files) != 10:
        print(f"Note: expected 10 CSVs, found {len(files)}")

    report = ["# Data quality summary", "", f"Files loaded: {len(files)}", ""]
    tables = {}

    for path in files:
        try:
            df = pd.read_csv(path, low_memory=False)
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
            print(f"\nCould not load {path.name}: {error}")
            report += [f"## {path.name}", f"- could not load: {error}", ""]
            continue
        tables[path.stem] = df
        print(f"\n{'=' * 60}\n{path.name}\nshape: {df.shape}\n\ndtypes:\n{df.dtypes}\n\nhead:\n{df.head()}")
        notes = anomalies(df) or ["no issues found by automated checks"]
        print("\nanomalies:", *notes, sep="\n  - ")
        report += [f"## {path.name}", f"- rows x columns: {df.shape[0]} x {df.shape[1]}"]
        report += [f"- {n}" for n in notes] + [""]

    master_name = find_table(tables, "fund_master")
    history_name = find_table(tables, "nav_history")
    if not master_name or not history_name:
        report += ["## AMFI code validation", "- NOT RUN: fund_master or nav_history file not found"]
    else:
        master, history = tables[master_name], tables[history_name]

        print(f"\n{'=' * 60}\nFund master exploration")
        for label, candidates in {
            "fund houses": ("fund_house", "amc", "amc_name"),
            "categories": ("category", "scheme_category"),
            "sub-categories": ("sub_category", "subcategory", "scheme_sub_category"),
            "risk grades": ("risk_grade", "risk_category", "risk_level", "risk"),
        }.items():
            col = find_column(master, candidates)
            if col is None:
                print(f"\n{label}: column not found. Columns are {list(master.columns)}")
                continue
            values = sorted(master[col].dropna().astype(str).str.strip().unique())
            print(f"\n{label} ({len(values)}):", *values, sep="\n  ")

        m_col, h_col = find_column(master, CODE_COLUMNS), find_column(history, CODE_COLUMNS)
        report += ["## AMFI code validation"]
        if m_col is None or h_col is None:
            report += ["- NOT RUN: AMFI code column not found"]
        else:
            in_master, in_history = set(clean_codes(master[m_col])), set(clean_codes(history[h_col]))
            missing = sorted(in_master - in_history)
            extra = sorted(in_history - in_master)
            report += [
                f"- codes in fund_master: {len(in_master)}",
                f"- codes in nav_history: {len(in_history)}",
                f"- in fund_master but missing from nav_history: {len(missing)} {missing}",
                f"- in nav_history but not in fund_master: {len(extra)} {extra}",
                f"- duplicated codes in fund_master: {int(clean_codes(master[m_col]).duplicated().sum())}",
                f"- result: {'PASS' if not missing else 'FAIL'}",
            ]

    REPORT.parent.mkdir(exist_ok=True)
    text = "\n".join(report) + "\n"
    REPORT.write_text(text, encoding="utf-8")
    print(f"\n{'=' * 60}\n{text}\nSaved to {REPORT}")


if __name__ == "__main__":
    main()
