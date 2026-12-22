-- Bluestock mutual fund star schema (SQLite)
PRAGMA foreign_keys = ON;
CREATE TABLE dim_fund (
  amfi_code INTEGER PRIMARY KEY, fund_house TEXT NOT NULL, scheme_name TEXT NOT NULL,
  category TEXT, sub_category TEXT, plan TEXT, launch_date TEXT, benchmark TEXT,
  expense_ratio_pct REAL, exit_load_pct REAL, min_sip_amount INTEGER, min_lumpsum_amount INTEGER,
  fund_manager TEXT, risk_category TEXT, sebi_category_code TEXT);
CREATE TABLE dim_date (
  date TEXT PRIMARY KEY, year INTEGER, quarter INTEGER, month INTEGER,
  month_name TEXT, day INTEGER, weekday TEXT, is_weekend INTEGER);
CREATE TABLE fact_nav (
  amfi_code INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
  date TEXT NOT NULL REFERENCES dim_date(date),
  nav REAL NOT NULL CHECK (nav > 0), is_filled INTEGER NOT NULL,
  PRIMARY KEY (amfi_code, date));
CREATE TABLE fact_transactions (
  transaction_id INTEGER PRIMARY KEY, investor_id TEXT NOT NULL,
  transaction_date TEXT NOT NULL REFERENCES dim_date(date),
  amfi_code INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
  transaction_type TEXT CHECK (transaction_type IN ('SIP','Lumpsum','Redemption')),
  amount_inr REAL CHECK (amount_inr > 0), state TEXT, city TEXT, city_tier TEXT, age_group TEXT,
  gender TEXT, annual_income_lakh REAL, payment_mode TEXT, kyc_status TEXT);
CREATE TABLE fact_performance (
  amfi_code INTEGER PRIMARY KEY REFERENCES dim_fund(amfi_code),
  return_1yr_pct REAL, return_3yr_pct REAL, return_5yr_pct REAL, benchmark_3yr_pct REAL,
  alpha REAL, beta REAL, sharpe_ratio REAL, sortino_ratio REAL, std_dev_ann_pct REAL,
  max_drawdown_pct REAL, aum_crore REAL, expense_ratio_pct REAL, morningstar_rating INTEGER,
  risk_grade TEXT, anomaly_flag INTEGER, anomaly_reason TEXT);
CREATE TABLE fact_aum (
  date TEXT NOT NULL REFERENCES dim_date(date), fund_house TEXT NOT NULL,
  aum_lakh_crore REAL, aum_crore REAL, num_schemes INTEGER, PRIMARY KEY (date, fund_house));
CREATE TABLE fact_sip_inflows (
  month TEXT PRIMARY KEY REFERENCES dim_date(date), sip_inflow_crore REAL,
  active_sip_accounts_crore REAL, new_sip_accounts_lakh REAL, sip_aum_lakh_crore REAL, yoy_growth_pct REAL);
CREATE TABLE fact_category_inflows (
  month TEXT NOT NULL REFERENCES dim_date(date), category TEXT NOT NULL, net_inflow_crore REAL,
  PRIMARY KEY (month, category));
CREATE TABLE fact_folio_count (
  month TEXT PRIMARY KEY REFERENCES dim_date(date), total_folios_crore REAL, equity_folios_crore REAL,
  debt_folios_crore REAL, hybrid_folios_crore REAL, others_folios_crore REAL);
CREATE TABLE fact_holdings (
  amfi_code INTEGER NOT NULL REFERENCES dim_fund(amfi_code), stock_symbol TEXT NOT NULL,
  stock_name TEXT, sector TEXT, weight_pct REAL, market_value_cr REAL, current_price_inr REAL,
  portfolio_date TEXT REFERENCES dim_date(date), PRIMARY KEY (amfi_code, stock_symbol, portfolio_date));
CREATE TABLE fact_benchmark (
  date TEXT NOT NULL REFERENCES dim_date(date), index_name TEXT NOT NULL, close_value REAL,
  PRIMARY KEY (date, index_name));
