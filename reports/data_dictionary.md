# Data Dictionary: Bluestock Mutual Fund Analytics

Database: `bluestock_mf.db` (SQLite). Schema: `sql/schema.sql`. Built by `clean_and_load.py` from the 10 source CSVs in `data/raw/`; cleaned copies are in `data/processed/`.

## How the tables connect

- `dim_fund` (one row per scheme) and `dim_date` (one row per day) are the two dimensions.
- Fact tables point to them: `amfi_code` links to `dim_fund`, and `date_key` links to `dim_date`.
- `date_key` is the date written as a number, YYYYMMDD (for example 20251231). Monthly files use the first day of the month.
- `fact_aum` uses `fund_house` text instead of a key; it matches `dim_fund.fund_house`.

## Units used in the data

- 1 lakh = 100,000. 1 crore = 10,000,000. 1 lakh crore = 1 trillion rupees.
- `_pct` columns are percentages (12.5 means 12.5%). `amount_inr` is in rupees.

## Tables at a glance

| Table | Rows | Source file | What it holds |
|---|---|---|---|
| `dim_fund` | 40 | 01_fund_master.csv | one row per mutual fund scheme (plan and option). |
| `dim_date` | 1,826 | Generated in clean_and_load.py | one row per calendar day, 1 Jan 2022 to 31 Dec 2026. |
| `fact_nav` | 64,320 | 02_nav_history.csv | daily NAV for each fund, one row per fund per calendar day. |
| `fact_transactions` | 32,778 | 08_investor_transactions.csv | one row per investor transaction (SIP, lumpsum or redemption). |
| `fact_performance` | 40 | 07_scheme_performance.csv | pre-computed performance and risk figures per fund, as provided. |
| `fact_aum` | 90 | 03_aum_by_fund_house.csv | assets under management per fund house at nine snapshot dates. |
| `fact_sip_inflows` | 48 | 04_monthly_sip_inflows.csv | monthly industry SIP statistics. |
| `fact_category_inflows` | 144 | 05_category_inflows.csv | monthly net inflow by fund category. |
| `fact_industry_folios` | 21 | 06_industry_folio_count.csv | industry folio counts by asset class. |
| `fact_benchmark_indices` | 8,050 | 10_benchmark_indices.csv | daily closing values of seven market indices. |
| `fact_portfolio_holdings` | 322 | 09_portfolio_holdings.csv | stock holdings per fund at 31 Dec 2025. |

## dim_fund

Dimension: one row per mutual fund scheme (plan and option).

**Source:** 01_fund_master.csv  
**Cleaning:** Text trimmed; launch_date converted to ISO format; duplicate amfi_code rows removed (none found); expense ratio checked against 0.1% to 2.5%.

| Column | Type | Key | Definition |
|---|---|---|---|
| `amfi_code` | INTEGER | PK | AMFI scheme code. A numeric ID for one plan and option of a scheme. Primary key. |
| `fund_house` | TEXT |  | Asset management company (AMC) that runs the scheme. |
| `scheme_name` | TEXT |  | Full scheme name including plan and option. |
| `category` | TEXT |  | Broad asset class: Equity or Debt. |
| `sub_category` | TEXT |  | SEBI-style sub-category, e.g. Large Cap, Mid Cap, Liquid, Gilt. |
| `plan` | TEXT |  | Regular (sold through a distributor) or Direct (bought directly, lower cost). |
| `launch_date` | TEXT |  | Date the scheme was launched (YYYY-MM-DD). |
| `benchmark` | TEXT |  | Index the scheme is measured against. |
| `expense_ratio_pct` | REAL |  | Annual fee charged by the fund as a percentage of assets (total expense ratio). |
| `exit_load_pct` | REAL |  | Fee charged on early redemption, as a percentage of the amount redeemed. |
| `min_sip_amount` | INTEGER |  | Minimum monthly SIP amount in rupees. |
| `min_lumpsum_amount` | INTEGER |  | Minimum one-time investment in rupees. |
| `fund_manager` | TEXT |  | Name of the lead fund manager. |
| `risk_category` | TEXT |  | Riskometer level: Low, Moderate, Moderately High, High or Very High. |
| `sebi_category_code` | TEXT |  | Internal category code for the SEBI scheme category (e.g. EC01 = Large Cap). |

## dim_date

Dimension: one row per calendar day, 1 Jan 2022 to 31 Dec 2026.

**Source:** Generated in clean_and_load.py  
**Cleaning:** Not loaded from a CSV. Monthly files use the first day of the month as their date_key.

| Column | Type | Key | Definition |
|---|---|---|---|
| `date_key` | INTEGER | PK | Integer date in YYYYMMDD form. Primary key used by all fact tables. |
| `full_date` | TEXT |  | Calendar date (YYYY-MM-DD). |
| `year` | INTEGER |  | Calendar year. |
| `quarter` | INTEGER |  | Calendar quarter, 1 to 4. |
| `month` | INTEGER |  | Calendar month number, 1 to 12. |
| `month_name` | TEXT |  | Calendar month name. |
| `year_month` | TEXT |  | Year and month as YYYY-MM. |
| `day_of_month` | INTEGER |  | Day of the month, 1 to 31. |
| `day_of_week` | INTEGER |  | Day of the week, 0 = Monday to 6 = Sunday. |
| `day_name` | TEXT |  | Name of the weekday. |
| `week_of_year` | INTEGER |  | ISO week number. |
| `is_weekend` | INTEGER |  | 1 if Saturday or Sunday, otherwise 0. |
| `is_month_end` | INTEGER |  | 1 if the last day of the month, otherwise 0. |
| `fiscal_year` | TEXT |  | Indian financial year (April to March), e.g. FY2024-25. |

## fact_nav

Fact: daily NAV for each fund, one row per fund per calendar day.

**Source:** 02_nav_history.csv  
**Cleaning:** Dates parsed, sorted by amfi_code and date, duplicates removed, NAV > 0 validated. Weekends forward-filled from the previous NAV and marked with is_forward_filled = 1 (every weekday already had a NAV in the source, even market holidays, so no other gaps needed filling). The source has 46,000 weekday rows; the table has 64,320 (18,320 filled).

| Column | Type | Key | Definition |
|---|---|---|---|
| `amfi_code` | INTEGER | PK, FK to dim_fund.amfi_code | Fund the NAV belongs to. Part of the primary key. Links to dim_fund. |
| `date_key` | INTEGER | PK, FK to dim_date.date_key | Date of the NAV. Part of the primary key. Links to dim_date. |
| `nav` | REAL |  | Net Asset Value per unit in rupees: the price of one unit of the fund at the end of the day. |
| `is_forward_filled` | INTEGER |  | 1 if this day had no NAV in the source (a Saturday or Sunday) and the previous NAV was carried forward; 0 for a NAV from the source file. |

## fact_transactions

Fact: one row per investor transaction (SIP, lumpsum or redemption).

**Source:** 08_investor_transactions.csv  
**Cleaning:** transaction_type standardised to SIP / Lumpsum / Redemption; amount_inr > 0 validated; dates converted to ISO; kyc_status checked against Verified / Pending; Gurugram rows listed under Delhi corrected to Haryana (873 rows). transaction_id added.

| Column | Type | Key | Definition |
|---|---|---|---|
| `transaction_id` | INTEGER | PK | Row number assigned during cleaning (ordered by date, investor, fund, type). Primary key. |
| `investor_id` | TEXT |  | Anonymised investor ID. |
| `date_key` | INTEGER | FK to dim_date.date_key | Transaction date. Links to dim_date. |
| `amfi_code` | INTEGER | FK to dim_fund.amfi_code | Fund transacted in. Links to dim_fund. |
| `transaction_type` | TEXT |  | SIP (monthly plan), Lumpsum (one-time purchase) or Redemption (units sold). |
| `amount_inr` | INTEGER |  | Transaction amount in rupees. Always positive; redemptions are money going out. |
| `state` | TEXT |  | Investor's state. |
| `city` | TEXT |  | Investor's city. |
| `city_tier` | TEXT |  | T30 = top 30 cities by AUM, B30 = beyond the top 30 (SEBI classification). |
| `age_group` | TEXT |  | Investor age band. |
| `gender` | TEXT |  | Investor gender as recorded. |
| `annual_income_lakh` | REAL |  | Investor's annual income in lakh rupees. |
| `payment_mode` | TEXT |  | How the payment was made: UPI, Net Banking, Cheque or Mandate. |
| `kyc_status` | TEXT |  | Know-Your-Customer status on this transaction: Verified or Pending. |

## fact_performance

Fact: pre-computed performance and risk figures per fund, as provided.

**Source:** 07_scheme_performance.csv  
**Cleaning:** All return columns validated as numeric; expense ratio checked against 0.1% to 2.5%; anomaly_flags column added.

| Column | Type | Key | Definition |
|---|---|---|---|
| `amfi_code` | INTEGER | PK, FK to dim_fund.amfi_code | Fund. Primary key. Links to dim_fund. |
| `return_1yr_pct` | REAL |  | 1-year return in percent, as provided in the source file. |
| `return_3yr_pct` | REAL |  | 3-year annualised return in percent, as provided. |
| `return_5yr_pct` | REAL |  | 5-year annualised return in percent, as provided. |
| `benchmark_3yr_pct` | REAL |  | 3-year annualised return of the fund's benchmark in percent. |
| `alpha` | REAL |  | Return above what the fund's market risk explains (excess return versus the benchmark), as provided. |
| `beta` | REAL |  | Sensitivity to the market: 1 means it moves with the market, below 1 less, above 1 more. |
| `sharpe_ratio` | REAL |  | Return above the risk-free rate per unit of total volatility. Higher is better. |
| `sortino_ratio` | REAL |  | Like Sharpe, but only counts downside volatility. |
| `std_dev_ann_pct` | REAL |  | Annualised standard deviation of returns in percent (volatility). |
| `max_drawdown_pct` | REAL |  | Largest peak-to-trough fall in NAV, in percent (negative number). |
| `aum_crore` | REAL |  | Scheme assets under management in crore rupees (1 crore = 10 million). |
| `expense_ratio_pct` | REAL |  | Annual expense ratio in percent. Matches dim_fund. |
| `morningstar_rating` | INTEGER |  | Star rating from 1 (lowest) to 5 (highest). |
| `anomaly_flags` | TEXT |  | Semicolon-separated list of data quality flags added during cleaning; NULL when none. See the known issues section. |

## fact_aum

Fact: assets under management per fund house at nine snapshot dates.

**Source:** 03_aum_by_fund_house.csv  
**Cleaning:** Dates converted to ISO; aum_lakh_crore x 100,000 checked against aum_crore (all agree). Snapshot dates are uneven.

| Column | Type | Key | Definition |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK to dim_date.date_key | Snapshot date. Part of the primary key. Links to dim_date. |
| `fund_house` | TEXT | PK | Asset management company. Part of the primary key. Matches dim_fund.fund_house (text match, no foreign key). |
| `aum_lakh_crore` | REAL |  | Assets under management in lakh crore rupees (1 lakh crore = 1 trillion). |
| `aum_crore` | REAL |  | Assets under management in crore rupees. |
| `num_schemes` | INTEGER |  | Number of schemes the fund house runs. |

## fact_sip_inflows

Fact: monthly industry SIP statistics.

**Source:** 04_monthly_sip_inflows.csv  
**Cleaning:** Month converted to a first-of-month date_key; anomaly_flag column added for outlier months.

| Column | Type | Key | Definition |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK to dim_date.date_key | First day of the month. Primary key. Links to dim_date. |
| `year_month` | TEXT |  | Month as YYYY-MM. |
| `sip_inflow_crore` | REAL |  | Money received through SIPs during the month, in crore rupees. |
| `active_sip_accounts_crore` | REAL |  | Number of active SIP accounts, in crore. |
| `new_sip_accounts_lakh` | REAL |  | New SIP accounts registered in the month, in lakh. |
| `sip_aum_lakh_crore` | REAL |  | Assets held through SIPs, in lakh crore rupees. |
| `yoy_growth_pct` | REAL |  | Year-on-year growth in sip_inflow_crore, in percent. NULL for 2022 (no earlier year). |
| `anomaly_flag` | TEXT |  | Set on months with unusual values (see known issues). |

## fact_category_inflows

Fact: monthly net inflow by fund category.

**Source:** 05_category_inflows.csv  
**Cleaning:** Month converted to a first-of-month date_key. Covers April 2024 to March 2025 only.

| Column | Type | Key | Definition |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK to dim_date.date_key | First day of the month. Part of the primary key. Links to dim_date. |
| `category` | TEXT | PK | Fund category, e.g. Large Cap, Liquid, Hybrid. |
| `net_inflow_crore` | REAL |  | Money in minus money out for the category that month, in crore rupees. |

## fact_industry_folios

Fact: industry folio counts by asset class.

**Source:** 06_industry_folio_count.csv  
**Cleaning:** Month converted to a first-of-month date_key. Months are not evenly spaced.

| Column | Type | Key | Definition |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK to dim_date.date_key | First day of the month. Primary key. Links to dim_date. |
| `year_month` | TEXT |  | Month as YYYY-MM. |
| `total_folios_crore` | REAL |  | Total investor accounts (folios) across the industry, in crore. |
| `equity_folios_crore` | REAL |  | Folios in equity schemes, in crore. |
| `debt_folios_crore` | REAL |  | Folios in debt schemes, in crore. |
| `hybrid_folios_crore` | REAL |  | Folios in hybrid schemes, in crore. |
| `others_folios_crore` | REAL |  | Folios in all other schemes, in crore. |

## fact_benchmark_indices

Fact: daily closing values of seven market indices.

**Source:** 10_benchmark_indices.csv  
**Cleaning:** Dates converted to ISO; duplicates and non-positive closes checked (none found).

| Column | Type | Key | Definition |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK to dim_date.date_key | Trading date. Part of the primary key. Links to dim_date. |
| `index_name` | TEXT | PK | NIFTY50, NIFTY100, NIFTY500, NIFTY_MIDCAP150, BSE_SMALLCAP, CRISIL_LIQUID or CRISIL_GILT. Part of the primary key. |
| `close_value` | REAL |  | Closing value of the index, in index points. |

## fact_portfolio_holdings

Fact: stock holdings per fund at 31 Dec 2025.

**Source:** 09_portfolio_holdings.csv  
**Cleaning:** portfolio_date converted to a date_key; weights per fund checked (sum to about 100%).

| Column | Type | Key | Definition |
|---|---|---|---|
| `amfi_code` | INTEGER | PK, FK to dim_fund.amfi_code | Fund holding the stock. Part of the primary key. Links to dim_fund. |
| `date_key` | INTEGER | PK, FK to dim_date.date_key | Portfolio date (31 Dec 2025). Part of the primary key. Links to dim_date. |
| `stock_symbol` | TEXT | PK | Stock exchange ticker. Part of the primary key. |
| `stock_name` | TEXT |  | Company name. |
| `sector` | TEXT |  | Industry sector of the company. |
| `weight_pct` | REAL |  | Share of the fund's portfolio held in this stock, in percent. |
| `market_value_cr` | REAL |  | Market value of the holding, in crore rupees. |
| `current_price_inr` | REAL |  | Stock price in rupees on the portfolio date, as provided. |

## Known data quality issues

These are in the source data. They were flagged or documented, and the values were kept as provided unless stated.

1. **Liquid fund ratios (`fact_performance`).** For ICICI Pru Liquid, Kotak Liquid and ABSL Liquid, `sharpe_ratio` equals `return_3yr_pct` exactly (7.68, 6.18, 5.14) and the Sortino values are above 8. This looks like a data error, so these rows carry the flags `sharpe_equals_3yr_return`, `sharpe_implausibly_high` and `sortino_implausibly_high`.
2. **SIP outliers (`fact_sip_inflows`).** New SIP accounts are 46.0 lakh in April 2025 (other months about 8 to 10), and SIP AUM jumps from 9.7 to 13.0 lakh crore between December 2024 and January 2025. Both months are flagged in `anomaly_flag`.
3. **Gurugram location (`fact_transactions`).** 873 Gurugram transactions were recorded under Delhi; Gurugram is in Haryana, so they were corrected to Haryana.
4. **Holding prices (`fact_portfolio_holdings`).** The same stock has different prices on the same date across funds (all 30 stocks). The values are kept as provided; do not use `current_price_inr` as a market price.
5. **Weekend and holiday NAVs (`fact_nav`).** The source has a NAV for every weekday, including market holidays such as 26 Jan 2024, where the NAV moves like on a normal day (so these are not real trading days), and none for weekends. Weekend rows are forward-filled and flagged `is_forward_filled = 1`. Filter on `is_forward_filled = 0` when computing returns, or the filled weekends will appear as zero returns.
6. **Uneven periods.** AUM snapshots (nine dates) and folio counts are not evenly spaced. Transactions run 1 Jan 2024 to 30 May 2025, category inflows April 2024 to March 2025, NAV 3 Jan 2022 to 29 May 2026, performance figures are a single snapshot.
7. **KYC status per transaction.** 1,974 investors appear with both Verified and Pending, so `kyc_status` describes the transaction, not the investor.
8. **Fund codes versus mfapi.in.** AMFI codes in these files do not match the same funds on mfapi.in (see README), so do not join live NAV data to these tables by code.
9. **Benchmarks versus funds.** In the NAV and index files, fund returns show almost no correlation with the indices (R-squared near 0), and Nifty 50 and Nifty 100 move in opposite directions, so alpha and beta computed from them are not meaningful.
