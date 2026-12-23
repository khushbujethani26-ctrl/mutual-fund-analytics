"""Day 2: clean the 10 raw CSVs, write them to data/processed/, build the SQLite star schema
and load everything into bluestock_mf.db.

Run from the project folder:  python clean_and_load.py
Needs: data/raw/*.csv (the 10 provided files) and sql/schema.sql
Writes: data/processed/*.csv, bluestock_mf.db, reports/cleaning_log.md
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, event, text

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DB = ROOT / "bluestock_mf.db"
SCHEMA = ROOT / "sql" / "schema.sql"
LOG_FILE = ROOT / "reports" / "cleaning_log.md"

LOG = []


def log(file, message):
    LOG.append((file, message))
    print(f"[{file}] {message}")


def iso(series, name, file):
    """Parse dates (ISO first, then day-first fallback) and return ISO strings."""
    parsed = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    bad = parsed.isna()
    if bad.any():
        parsed[bad] = pd.to_datetime(series[bad], dayfirst=True, errors="coerce", format="mixed")
    if parsed.isna().any():
        log(file, f"{name}: {int(parsed.isna().sum())} unreadable dates")
    return parsed


def strip_text(df):
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    return df


# ------------------------------------------------------------------ cleaners

def clean_fund_master():
    f = "01_fund_master"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    df["launch_date"] = iso(df["launch_date"], "launch_date", f).dt.strftime("%Y-%m-%d")
    before = len(df)
    df = df.drop_duplicates("amfi_code")
    log(f, f"duplicate amfi_code rows removed: {before - len(df)}")
    out_of_range = ((df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5)).sum()
    log(f, f"expense_ratio_pct outside 0.1 to 2.5: {int(out_of_range)}")
    return df


def clean_nav(fund_codes):
    f = "02_nav_history"
    df = pd.read_csv(RAW / f"{f}.csv")
    n0 = len(df)
    df["date"] = iso(df["date"], "date", f)
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["date", "amfi_code"])
    df = df.sort_values(["amfi_code", "date"])
    dup = df.duplicated(["amfi_code", "date"], keep="last").sum()
    df = df.drop_duplicates(["amfi_code", "date"], keep="last")
    log(f, f"duplicate (amfi_code, date) rows removed: {int(dup)}")
    bad = (df["nav"].isna() | (df["nav"] <= 0))
    log(f, f"rows with missing or non-positive NAV removed before filling: {int(bad.sum())}")
    df = df[~bad]
    unknown = set(df["amfi_code"]) - set(fund_codes)
    log(f, f"amfi_codes not in fund master: {sorted(unknown)}")
    weekday_rows = int((df["date"].dt.dayofweek >= 5).sum())
    log(f, f"source rows on weekends: {weekday_rows} (source has weekdays only)")

    # forward-fill every calendar day (weekends) per fund
    full = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    wide = df.pivot(index="date", columns="amfi_code", values="nav").reindex(full)
    observed = wide.notna()
    filled = wide.ffill()
    out = (filled.stack().rename("nav").reset_index()
           .rename(columns={"level_0": "date", "level_1": "amfi_code"}))
    flag = (~observed).stack().rename("is_forward_filled").reset_index(drop=True)
    out["is_forward_filled"] = flag.astype(int).values
    out = out[["amfi_code", "date", "nav", "is_forward_filled"]].sort_values(["amfi_code", "date"])
    assert (out["nav"] > 0).all()
    log(f, f"source rows kept: {len(df)} of {n0}; calendar-day rows after forward fill: {len(out)} "
           f"({int(out['is_forward_filled'].sum())} filled)")
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out.reset_index(drop=True), len(df)


def clean_aum():
    f = "03_aum_by_fund_house"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    df["date"] = iso(df["date"], "date", f).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(["date", "fund_house"])
    mismatch = int((abs(df["aum_lakh_crore"] * 100000 - df["aum_crore"]) > 1).sum())
    log(f, f"rows where aum_lakh_crore x 100000 differs from aum_crore: {mismatch}")
    log(f, f"snapshot dates are uneven ({df['date'].nunique()} dates, not a regular interval)")
    return df.sort_values(["date", "fund_house"])


def clean_sip():
    f = "04_monthly_sip_inflows"
    df = pd.read_csv(RAW / f"{f}.csv")
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.strftime("%Y-%m")
    df = df.drop_duplicates("month").sort_values("month").reset_index(drop=True)
    df["anomaly_flag"] = pd.NA
    med = df["new_sip_accounts_lakh"].median()
    spike = df["new_sip_accounts_lakh"] > 3 * med
    df.loc[spike, "anomaly_flag"] = "new_sip_accounts_spike"
    jump = df["sip_aum_lakh_crore"].pct_change() > 0.25
    df.loc[jump, "anomaly_flag"] = df.loc[jump, "anomaly_flag"].fillna("") + "sip_aum_jump"
    log(f, f"rows flagged: {df.loc[spike | jump, 'month'].tolist()} (kept, not changed)")
    log(f, f"yoy_growth_pct is blank for {int(df['yoy_growth_pct'].isna().sum())} months of 2022 (no prior year); left as NULL")
    return df


def clean_category():
    f = "05_category_inflows"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.strftime("%Y-%m")
    df = df.drop_duplicates(["month", "category"]).sort_values(["month", "category"])
    log(f, "covers April 2024 to March 2025 only")
    return df


def clean_folios():
    f = "06_industry_folio_count"
    df = pd.read_csv(RAW / f"{f}.csv")
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.strftime("%Y-%m")
    parts = df[["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]].sum(axis=1)
    gap = (df["total_folios_crore"] - parts).abs().max()
    log(f, f"largest gap between total and sum of components: {gap:.3f} crore (rounding)")
    log(f, "month intervals are uneven")
    return df.drop_duplicates("month").sort_values("month")


def clean_performance(master):
    f = "07_scheme_performance"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    num = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta",
           "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct", "aum_crore",
           "expense_ratio_pct", "morningstar_rating"]
    for col in num:
        converted = pd.to_numeric(df[col], errors="coerce")
        bad = int((converted.isna() & df[col].notna()).sum())
        log(f, f"{col}: non-numeric values turned into NULL: {bad}")
        df[col] = converted
    flags = pd.Series([[] for _ in range(len(df))], index=df.index)

    def add(mask, label):
        for i in df.index[mask]:
            flags[i].append(label)
        log(f, f"flag '{label}': {int(mask.sum())} rows")

    add((df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5), "expense_ratio_out_of_range")
    add(df["sharpe_ratio"] == df["return_3yr_pct"], "sharpe_equals_3yr_return")
    add(df["sharpe_ratio"] > 3, "sharpe_implausibly_high")
    add(df["sortino_ratio"] > 5, "sortino_implausibly_high")
    add(df["max_drawdown_pct"] > 0, "positive_max_drawdown")
    add(df["return_5yr_pct"].isna(), "missing_5yr_return")
    merged = df.merge(master[["amfi_code", "expense_ratio_pct"]], on="amfi_code", suffixes=("", "_master"))
    add((merged["expense_ratio_pct"] - merged["expense_ratio_pct_master"]).abs().gt(0.001).values,
        "expense_differs_from_fund_master")
    add(~df["amfi_code"].isin(master["amfi_code"]), "amfi_code_not_in_fund_master")
    df["anomaly_flags"] = flags.apply(lambda x: ";".join(x) if x else pd.NA)
    return df.drop_duplicates("amfi_code")


def clean_transactions(fund_codes):
    f = "08_investor_transactions"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    n0 = len(df)
    mapping = {"sip": "SIP", "systematic investment plan": "SIP", "lumpsum": "Lumpsum", "lump sum": "Lumpsum",
               "purchase": "Lumpsum", "redemption": "Redemption", "redeem": "Redemption", "withdrawal": "Redemption"}
    std = df["transaction_type"].str.lower().map(mapping)
    log(f, f"transaction_type values not recognised (dropped): {int(std.isna().sum())}")
    df["transaction_type"] = std
    df = df.dropna(subset=["transaction_type"])
    df["transaction_date"] = iso(df["transaction_date"], "transaction_date", f)
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    bad_amount = df["amount_inr"].isna() | (df["amount_inr"] <= 0)
    log(f, f"rows with amount <= 0 or missing (dropped): {int(bad_amount.sum())}")
    df = df[~bad_amount & df["transaction_date"].notna()]
    df["amount_inr"] = df["amount_inr"].astype(int)
    kyc_map = {"verified": "Verified", "pending": "Pending"}
    kyc = df["kyc_status"].str.lower().map(kyc_map)
    log(f, f"kyc_status values outside the enum Verified/Pending (dropped): {int(kyc.isna().sum())}")
    df["kyc_status"] = kyc
    df = df.dropna(subset=["kyc_status"])
    unknown = ~df["amfi_code"].isin(fund_codes)
    log(f, f"rows with amfi_code not in fund master (dropped): {int(unknown.sum())}")
    df = df[~unknown]
    gur = (df["city"] == "Gurugram") & (df["state"] != "Haryana")
    df.loc[gur, "state"] = "Haryana"
    log(f, f"Gurugram rows with state 'Delhi' corrected to Haryana: {int(gur.sum())}")
    dup = df.duplicated().sum()
    df = df.drop_duplicates()
    log(f, f"fully duplicated rows removed: {int(dup)}")
    inconsistent = int((df.groupby("investor_id")["kyc_status"].nunique() > 1).sum())
    log(f, f"investors with both Verified and Pending rows: {inconsistent} (kept; kyc_status is per transaction)")
    log(f, f"transactions dated on a weekend: {int((df['transaction_date'].dt.dayofweek >= 5).sum())} (kept)")
    df = df.sort_values(["transaction_date", "investor_id", "amfi_code", "transaction_type"]).reset_index(drop=True)
    df.insert(0, "transaction_id", np.arange(1, len(df) + 1))
    df["transaction_date"] = df["transaction_date"].dt.strftime("%Y-%m-%d")
    log(f, f"rows kept: {len(df)} of {n0}")
    return df


def clean_holdings(fund_codes):
    f = "09_portfolio_holdings"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    df["portfolio_date"] = iso(df["portfolio_date"], "portfolio_date", f).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(["amfi_code", "portfolio_date", "stock_symbol"])
    log(f, f"rows with amfi_code not in fund master: {int((~df['amfi_code'].isin(fund_codes)).sum())}")
    totals = df.groupby("amfi_code")["weight_pct"].sum()
    log(f, f"weight_pct per fund sums to {totals.min():.2f} to {totals.max():.2f} across {len(totals)} funds")
    price_spread = df.groupby(["stock_symbol", "portfolio_date"])["current_price_inr"].agg(["min", "max"])
    log(f, f"stocks whose price differs across funds on the same date: "
           f"{int((price_spread['max'] > price_spread['min']).sum())} of {len(price_spread)} (source issue, kept)")
    return df


def clean_benchmarks():
    f = "10_benchmark_indices"
    df = strip_text(pd.read_csv(RAW / f"{f}.csv"))
    df["date"] = iso(df["date"], "date", f).dt.strftime("%Y-%m-%d")
    dup = df.duplicated(["date", "index_name"]).sum()
    df = df.drop_duplicates(["date", "index_name"]).sort_values(["index_name", "date"])
    bad = int((df["close_value"] <= 0).sum())
    df = df[df["close_value"] > 0]
    log(f, f"duplicates removed: {int(dup)}; non-positive closes removed: {bad}")
    return df


# ------------------------------------------------------------------ dim_date

def build_dim_date():
    days = pd.date_range("2022-01-01", "2026-12-31", freq="D")
    d = pd.DataFrame({"full_date": days})
    d["date_key"] = d["full_date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["full_date"].dt.year
    d["quarter"] = d["full_date"].dt.quarter
    d["month"] = d["full_date"].dt.month
    d["month_name"] = d["full_date"].dt.month_name()
    d["year_month"] = d["full_date"].dt.strftime("%Y-%m")
    d["day_of_month"] = d["full_date"].dt.day
    d["day_of_week"] = d["full_date"].dt.dayofweek
    d["day_name"] = d["full_date"].dt.day_name()
    d["week_of_year"] = d["full_date"].dt.isocalendar().week.astype(int)
    d["is_weekend"] = (d["day_of_week"] >= 5).astype(int)
    d["is_month_end"] = d["full_date"].dt.is_month_end.astype(int)
    start = np.where(d["month"] >= 4, d["year"], d["year"] - 1)
    d["fiscal_year"] = ["FY%d-%02d" % (y, (y + 1) % 100) for y in start]
    d["full_date"] = d["full_date"].dt.strftime("%Y-%m-%d")
    return d[["date_key", "full_date", "year", "quarter", "month", "month_name", "year_month", "day_of_month",
              "day_of_week", "day_name", "week_of_year", "is_weekend", "is_month_end", "fiscal_year"]]


def date_key(series):
    return pd.to_datetime(series).dt.strftime("%Y%m%d").astype(int)


def month_key(series):
    return pd.to_datetime(series + "-01").dt.strftime("%Y%m%d").astype(int)


# ---------------------------------------------------------------------- main

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(exist_ok=True)

    master = clean_fund_master()
    codes = set(master["amfi_code"])
    nav, nav_source_rows = clean_nav(codes)
    aum = clean_aum()
    sip = clean_sip()
    cat = clean_category()
    folio = clean_folios()
    perf = clean_performance(master)
    tx = clean_transactions(codes)
    hold = clean_holdings(codes)
    bench = clean_benchmarks()

    cleaned = {
        "01_fund_master": master, "02_nav_history": nav, "03_aum_by_fund_house": aum,
        "04_monthly_sip_inflows": sip, "05_category_inflows": cat, "06_industry_folio_count": folio,
        "07_scheme_performance": perf, "08_investor_transactions": tx, "09_portfolio_holdings": hold,
        "10_benchmark_indices": bench,
    }
    for name, df in cleaned.items():
        df.to_csv(OUT / f"{name}.csv", index=False)

    # ---- build the database
    engine = create_engine(f"sqlite:///{DB}")

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    raw = engine.raw_connection()
    raw.executescript(SCHEMA.read_text(encoding="utf-8"))
    raw.commit()
    raw.close()

    tables = {
        "dim_fund": master,
        "dim_date": build_dim_date(),
        "fact_nav": nav.assign(date_key=date_key(nav["date"]))[["amfi_code", "date_key", "nav", "is_forward_filled"]],
        "fact_transactions": tx.assign(date_key=date_key(tx["transaction_date"]))[
            ["transaction_id", "investor_id", "date_key", "amfi_code", "transaction_type", "amount_inr", "state",
             "city", "city_tier", "age_group", "gender", "annual_income_lakh", "payment_mode", "kyc_status"]],
        "fact_performance": perf.drop(columns=["scheme_name", "fund_house", "category", "plan", "risk_grade"]),
        "fact_aum": aum.assign(date_key=date_key(aum["date"])).drop(columns="date")[
            ["date_key", "fund_house", "aum_lakh_crore", "aum_crore", "num_schemes"]],
        "fact_sip_inflows": sip.assign(date_key=month_key(sip["month"])).rename(columns={"month": "year_month"})[
            ["date_key", "year_month", "sip_inflow_crore", "active_sip_accounts_crore", "new_sip_accounts_lakh",
             "sip_aum_lakh_crore", "yoy_growth_pct", "anomaly_flag"]],
        "fact_category_inflows": cat.assign(date_key=month_key(cat["month"]))[["date_key", "category", "net_inflow_crore"]],
        "fact_industry_folios": folio.assign(date_key=month_key(folio["month"])).rename(columns={"month": "year_month"})[
            ["date_key", "year_month", "total_folios_crore", "equity_folios_crore", "debt_folios_crore",
             "hybrid_folios_crore", "others_folios_crore"]],
        "fact_benchmark_indices": bench.assign(date_key=date_key(bench["date"]))[["date_key", "index_name", "close_value"]],
        "fact_portfolio_holdings": hold.assign(date_key=date_key(hold["portfolio_date"])).drop(columns="portfolio_date")[
            ["amfi_code", "date_key", "stock_symbol", "stock_name", "sector", "weight_pct", "market_value_cr",
             "current_price_inr"]],
    }
    order = ["dim_fund", "dim_date", "fact_nav", "fact_transactions", "fact_performance", "fact_aum",
             "fact_sip_inflows", "fact_category_inflows", "fact_industry_folios", "fact_benchmark_indices",
             "fact_portfolio_holdings"]
    for name in order:
        tables[name].to_sql(name, engine, if_exists="append", index=False, chunksize=2000)

    # ---- verify
    source_rows = {p.stem: len(pd.read_csv(p)) for p in sorted(RAW.glob("*.csv"))}
    mapping = {"01_fund_master": "dim_fund", "02_nav_history": "fact_nav", "03_aum_by_fund_house": "fact_aum",
               "04_monthly_sip_inflows": "fact_sip_inflows", "05_category_inflows": "fact_category_inflows",
               "06_industry_folio_count": "fact_industry_folios", "07_scheme_performance": "fact_performance",
               "08_investor_transactions": "fact_transactions", "09_portfolio_holdings": "fact_portfolio_holdings",
               "10_benchmark_indices": "fact_benchmark_indices"}
    lines = ["| Source CSV | Source rows | Cleaned CSV rows | Table | Rows in DB | Check |", "|---|---|---|---|---|---|"]
    ok_all = True
    with engine.connect() as conn:
        for src, table in mapping.items():
            in_db = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            cleaned_rows = len(cleaned[src])
            if src == "02_nav_history":
                observed = conn.execute(text("SELECT COUNT(*) FROM fact_nav WHERE is_forward_filled = 0")).scalar()
                ok = in_db == cleaned_rows and observed == nav_source_rows == source_rows[src]
                note = f"OK ({observed} original + {in_db - observed} forward-filled)" if ok else "MISMATCH"
            else:
                ok = in_db == cleaned_rows == source_rows[src]
                note = "OK" if ok else "MISMATCH"
            ok_all &= ok
            lines.append(f"| {src}.csv | {source_rows[src]} | {cleaned_rows} | {table} | {in_db} | {note} |")
        lines.append(f"| (generated) | - | - | dim_date | {conn.execute(text('SELECT COUNT(*) FROM dim_date')).scalar()} | - |")
        fk = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        integrity = conn.execute(text("PRAGMA integrity_check")).scalar()
    print("\n".join(lines))
    print("foreign key violations:", len(fk), "| integrity_check:", integrity)
    assert ok_all, "row count mismatch"
    assert not fk, "foreign key violations"

    LOG_FILE.write_text(
        "# Cleaning log (Day 2)\n\nGenerated by `clean_and_load.py`.\n\n## Actions and findings\n\n"
        + "\n".join(f"- **{f}**: {m}" for f, m in LOG)
        + "\n\n## Row count verification\n\n" + "\n".join(lines)
        + f"\n\nForeign key violations: {len(fk)}. SQLite integrity_check: {integrity}.\n",
        encoding="utf-8")
    print("Done. Database:", DB)


if __name__ == "__main__":
    main()
