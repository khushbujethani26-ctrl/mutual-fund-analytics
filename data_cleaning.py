"""Day 2: clean the 10 CSVs, then load them into bluestock_mf.db. Run: python data_cleaning.py"""
from pathlib import Path
import sqlite3
import pandas as pd
try:
    from sqlalchemy import create_engine
except ImportError:  # pandas can also write through sqlite3
    create_engine = None

ROOT = Path(__file__).resolve().parent
RAW, OUT, DB = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "bluestock_mf.db"
OUT.mkdir(parents=True, exist_ok=True)

# file name -> table
FILES = {"01_fund_master": "dim_fund", "02_nav_history": "fact_nav", "03_aum_by_fund_house": "fact_aum",
         "04_monthly_sip_inflows": "fact_sip_inflows", "05_category_inflows": "fact_category_inflows",
         "06_industry_folio_count": "fact_folio_count", "07_scheme_performance": "fact_performance",
         "08_investor_transactions": "fact_transactions", "09_portfolio_holdings": "fact_holdings",
         "10_benchmark_indices": "fact_benchmark"}
data = {n: pd.read_csv(RAW / f"{n}.csv").drop_duplicates() for n in FILES}
for df in data.values():
    for c in df.select_dtypes(include=["object", "string"]):
        df[c] = df[c].str.strip()

def to_date(s):
    return pd.to_datetime(s, errors="raise").dt.strftime("%Y-%m-%d")

for name, col in [("01_fund_master", "launch_date"), ("03_aum_by_fund_house", "date"),
                  ("09_portfolio_holdings", "portfolio_date"), ("10_benchmark_indices", "date"),
                  ("04_monthly_sip_inflows", "month"), ("05_category_inflows", "month"),
                  ("06_industry_folio_count", "month")]:
    data[name][col] = to_date(data[name][col])

# 1. NAV: sort, de-duplicate, forward-fill every calendar day
nav = data["02_nav_history"]
nav["date"] = pd.to_datetime(nav["date"])
nav = nav.drop_duplicates(["amfi_code", "date"]).sort_values(["amfi_code", "date"])
filled = []
for code, g in nav.groupby("amfi_code"):
    s = g.set_index("date")["nav"]
    full = s.reindex(pd.date_range(s.index.min(), s.index.max()))
    filled.append(pd.DataFrame({"amfi_code": code, "date": full.index.strftime("%Y-%m-%d"),
                                "nav": full.ffill().values, "is_filled": full.isna().astype(int).values}))
nav = pd.concat(filled, ignore_index=True)
assert (nav["nav"] > 0).all(), "NAV must be above 0"
data["02_nav_history"] = nav

# 2. Transactions
tx = data["08_investor_transactions"]
types = {"sip": "SIP", "lumpsum": "Lumpsum", "lump sum": "Lumpsum", "redemption": "Redemption"}
tx["transaction_type"] = tx["transaction_type"].str.lower().map(types)
tx["transaction_date"] = to_date(tx["transaction_date"])
tx["kyc_status"] = tx["kyc_status"].str.title()
assert tx["transaction_type"].notna().all(), "Unknown transaction type"
assert (tx["amount_inr"] > 0).all(), "Amount must be above 0"
assert tx["kyc_status"].isin(["Verified", "Pending"]).all(), "Unknown KYC status"
tx.insert(0, "transaction_id", range(1, len(tx) + 1))

# 3. Scheme performance: numeric check, expense range, flags (rows are kept, not deleted)
perf = data["07_scheme_performance"]
num = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta",
       "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct", "expense_ratio_pct"]
perf[num] = perf[num].apply(pd.to_numeric, errors="coerce")

def reasons(r):
    out = []
    if r[num].isna().any(): out.append("non-numeric or missing value")
    if not 0.1 <= r["expense_ratio_pct"] <= 2.5: out.append("expense ratio out of range")
    if abs(r["sharpe_ratio"]) > 3: out.append("unusually high Sharpe ratio")
    if r["max_drawdown_pct"] > 0: out.append("positive drawdown")
    return "; ".join(out)

perf["anomaly_reason"] = perf.apply(reasons, axis=1)
perf["anomaly_flag"] = (perf["anomaly_reason"] != "").astype(int)

for n, df in data.items():
    df.to_csv(OUT / f"{n}.csv", index=False)

# 4 and 5. Build the database
all_dates = pd.concat([data[n][c] for n, c in [
    ("02_nav_history", "date"), ("03_aum_by_fund_house", "date"), ("04_monthly_sip_inflows", "month"),
    ("05_category_inflows", "month"), ("06_industry_folio_count", "month"),
    ("08_investor_transactions", "transaction_date"), ("09_portfolio_holdings", "portfolio_date"),
    ("10_benchmark_indices", "date")]])
d = pd.to_datetime(sorted(all_dates.unique()))
dim_date = pd.DataFrame({"date": d.strftime("%Y-%m-%d"), "year": d.year, "quarter": d.quarter,
                         "month": d.month, "month_name": d.month_name(), "day": d.day,
                         "weekday": d.day_name(), "is_weekend": (d.dayofweek >= 5).astype(int)})

DB.unlink(missing_ok=True)
con = sqlite3.connect(DB)
con.executescript((ROOT / "schema.sql").read_text())
con.close()

engine = create_engine(f"sqlite:///{DB.as_posix()}") if create_engine else sqlite3.connect(DB)
dim_date.to_sql("dim_date", engine, if_exists="append", index=False)
for n, table in FILES.items():  # dim_fund is first
    df = data[n]
    if table == "fact_performance":  # names and plan already live in dim_fund
        df = df.drop(columns=["scheme_name", "fund_house", "category", "plan"])
    df.to_sql(table, engine, if_exists="append", index=False)
    rows = pd.read_sql(f"SELECT COUNT(*) AS n FROM {table}", engine)["n"][0]
    assert rows == len(data[n]), f"Row count mismatch in {table}"
    print(f"{n:28s} raw={len(pd.read_csv(RAW / f'{n}.csv')):6d} cleaned={len(data[n]):6d} database={rows:6d}")
if create_engine:
    engine.dispose()
else:
    engine.commit()
    engine.close()

con = sqlite3.connect(DB)
assert not con.execute("PRAGMA foreign_key_check").fetchall(), "Foreign key problem"
con.close()
print("Done. All checks passed.")
