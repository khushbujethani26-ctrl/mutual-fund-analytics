-- Bluestock Mutual Fund Analytics: SQLite star schema
-- Run with foreign keys switched on:  PRAGMA foreign_keys = ON;
-- Keys: date_key is an integer YYYYMMDD that points to dim_date.
--       Monthly files use the first day of the month as their date_key.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_portfolio_holdings;
DROP TABLE IF EXISTS fact_benchmark_indices;
DROP TABLE IF EXISTS fact_industry_folios;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_sip_inflows;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

-- ---------------------------------------------------------------- dimensions

CREATE TABLE dim_fund (
    amfi_code           INTEGER PRIMARY KEY,
    fund_house          TEXT    NOT NULL,
    scheme_name         TEXT    NOT NULL,
    category            TEXT    NOT NULL,              -- Equity / Debt
    sub_category        TEXT    NOT NULL,
    plan                TEXT    NOT NULL CHECK (plan IN ('Regular', 'Direct')),
    launch_date         TEXT,                          -- ISO date
    benchmark           TEXT,
    expense_ratio_pct   REAL    CHECK (expense_ratio_pct BETWEEN 0.1 AND 2.5),
    exit_load_pct       REAL    CHECK (exit_load_pct >= 0),
    min_sip_amount      INTEGER CHECK (min_sip_amount >= 0),
    min_lumpsum_amount  INTEGER CHECK (min_lumpsum_amount >= 0),
    fund_manager        TEXT,
    risk_category       TEXT,
    sebi_category_code  TEXT
);

CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,               -- YYYYMMDD
    full_date       TEXT    NOT NULL UNIQUE,           -- ISO date
    year            INTEGER NOT NULL,
    quarter         INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month           INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name      TEXT    NOT NULL,
    year_month      TEXT    NOT NULL,                  -- YYYY-MM
    day_of_month    INTEGER NOT NULL,
    day_of_week     INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),  -- 0 = Monday
    day_name        TEXT    NOT NULL,
    week_of_year    INTEGER NOT NULL,
    is_weekend      INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    is_month_end    INTEGER NOT NULL CHECK (is_month_end IN (0, 1)),
    fiscal_year     TEXT    NOT NULL                   -- Indian FY (Apr-Mar), e.g. FY2024-25
);

-- --------------------------------------------------------------------- facts

CREATE TABLE fact_nav (
    amfi_code          INTEGER NOT NULL REFERENCES dim_fund (amfi_code),
    date_key           INTEGER NOT NULL REFERENCES dim_date (date_key),
    nav                REAL    NOT NULL CHECK (nav > 0),
    is_forward_filled  INTEGER NOT NULL DEFAULT 0 CHECK (is_forward_filled IN (0, 1)),
    PRIMARY KEY (amfi_code, date_key)
);

CREATE TABLE fact_transactions (
    transaction_id      INTEGER PRIMARY KEY,
    investor_id         TEXT    NOT NULL,
    date_key            INTEGER NOT NULL REFERENCES dim_date (date_key),
    amfi_code           INTEGER NOT NULL REFERENCES dim_fund (amfi_code),
    transaction_type    TEXT    NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr          INTEGER NOT NULL CHECK (amount_inr > 0),
    state               TEXT,
    city                TEXT,
    city_tier           TEXT    CHECK (city_tier IN ('T30', 'B30')),
    age_group           TEXT,
    gender              TEXT,
    annual_income_lakh  REAL,
    payment_mode        TEXT,
    kyc_status          TEXT    NOT NULL CHECK (kyc_status IN ('Verified', 'Pending'))
);

CREATE TABLE fact_performance (
    amfi_code           INTEGER PRIMARY KEY REFERENCES dim_fund (amfi_code),
    return_1yr_pct      REAL,
    return_3yr_pct      REAL,
    return_5yr_pct      REAL,
    benchmark_3yr_pct   REAL,
    alpha               REAL,
    beta                REAL,
    sharpe_ratio        REAL,
    sortino_ratio       REAL,
    std_dev_ann_pct     REAL,
    max_drawdown_pct    REAL,
    aum_crore           REAL,
    expense_ratio_pct   REAL CHECK (expense_ratio_pct BETWEEN 0.1 AND 2.5),
    morningstar_rating  INTEGER CHECK (morningstar_rating BETWEEN 1 AND 5),
    anomaly_flags       TEXT                          -- semicolon separated, NULL when clean
);

CREATE TABLE fact_aum (
    date_key         INTEGER NOT NULL REFERENCES dim_date (date_key),
    fund_house       TEXT    NOT NULL,                -- matches dim_fund.fund_house
    aum_lakh_crore   REAL    NOT NULL,
    aum_crore        REAL    NOT NULL,
    num_schemes      INTEGER,
    PRIMARY KEY (date_key, fund_house)
);

-- ------------------------------------- supporting facts for the other files

CREATE TABLE fact_sip_inflows (
    date_key                   INTEGER PRIMARY KEY REFERENCES dim_date (date_key),  -- month start
    year_month                 TEXT    NOT NULL UNIQUE,
    sip_inflow_crore           REAL,
    active_sip_accounts_crore  REAL,
    new_sip_accounts_lakh      REAL,
    sip_aum_lakh_crore         REAL,
    yoy_growth_pct             REAL,                  -- NULL for 2022 (no prior year)
    anomaly_flag               TEXT
);

CREATE TABLE fact_category_inflows (
    date_key          INTEGER NOT NULL REFERENCES dim_date (date_key),                 -- month start
    category          TEXT    NOT NULL,
    net_inflow_crore  REAL    NOT NULL,
    PRIMARY KEY (date_key, category)
);

CREATE TABLE fact_industry_folios (
    date_key              INTEGER PRIMARY KEY REFERENCES dim_date (date_key),          -- month start
    year_month            TEXT    NOT NULL UNIQUE,
    total_folios_crore    REAL,
    equity_folios_crore   REAL,
    debt_folios_crore     REAL,
    hybrid_folios_crore   REAL,
    others_folios_crore   REAL
);

CREATE TABLE fact_benchmark_indices (
    date_key     INTEGER NOT NULL REFERENCES dim_date (date_key),
    index_name   TEXT    NOT NULL,
    close_value  REAL    NOT NULL CHECK (close_value > 0),
    PRIMARY KEY (date_key, index_name)
);

CREATE TABLE fact_portfolio_holdings (
    amfi_code          INTEGER NOT NULL REFERENCES dim_fund (amfi_code),
    date_key           INTEGER NOT NULL REFERENCES dim_date (date_key),
    stock_symbol       TEXT    NOT NULL,
    stock_name         TEXT,
    sector             TEXT,
    weight_pct         REAL    CHECK (weight_pct > 0 AND weight_pct <= 100),
    market_value_cr    REAL,
    current_price_inr  REAL,
    PRIMARY KEY (amfi_code, date_key, stock_symbol)
);

-- ------------------------------------------------------------------- indexes

CREATE INDEX idx_nav_date          ON fact_nav (date_key);
CREATE INDEX idx_tx_fund           ON fact_transactions (amfi_code);
CREATE INDEX idx_tx_date           ON fact_transactions (date_key);
CREATE INDEX idx_tx_state          ON fact_transactions (state);
CREATE INDEX idx_tx_investor       ON fact_transactions (investor_id);
CREATE INDEX idx_fund_house        ON dim_fund (fund_house);
CREATE INDEX idx_holdings_symbol   ON fact_portfolio_holdings (stock_symbol);
