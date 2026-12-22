# Data dictionary

## dim_fund
Source: 01_fund_master

| Column | Type | Definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme code |
| fund_house | TEXT | Asset management company |
| scheme_name | TEXT | Full scheme name |
| category | TEXT | Fund category |
| sub_category | TEXT | Fund sub-category |
| plan | TEXT | Regular or Direct |
| launch_date | TEXT | Scheme launch date |
| benchmark | TEXT | Index the fund is compared with |
| expense_ratio_pct | REAL | Annual fund expense, % of assets |
| exit_load_pct | REAL | Charge on early exit, % |
| min_sip_amount | INTEGER | Minimum SIP, INR |
| min_lumpsum_amount | INTEGER | Minimum one-time investment, INR |
| fund_manager | TEXT | Fund manager name |
| risk_category | TEXT | Risk level of the fund |
| sebi_category_code | TEXT | Category code |

## fact_nav
Source: 02_nav_history

| Column | Type | Definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme code |
| date | TEXT | Calendar date |
| nav | REAL | Net asset value per unit, INR |
| is_filled | INTEGER | 1 if forward-filled (no NAV in source for that day) |

## fact_aum
Source: 03_aum_by_fund_house

| Column | Type | Definition |
|---|---|---|
| date | TEXT | Calendar date |
| fund_house | TEXT | Asset management company |
| aum_lakh_crore | REAL | AUM, INR lakh crore |
| aum_crore | REAL | Assets under management, INR crore |
| num_schemes | INTEGER | Number of schemes |

## fact_sip_inflows
Source: 04_monthly_sip_inflows

| Column | Type | Definition |
|---|---|---|
| month | TEXT | Month, stored as its first day |
| sip_inflow_crore | REAL | SIP money received in the month, INR crore |
| active_sip_accounts_crore | REAL | Active SIP accounts, crore |
| new_sip_accounts_lakh | REAL | New SIP accounts, lakh |
| sip_aum_lakh_crore | REAL | SIP assets, INR lakh crore |
| yoy_growth_pct | REAL | Growth over same month last year, % (blank for first 12 months) |

## fact_category_inflows
Source: 05_category_inflows

| Column | Type | Definition |
|---|---|---|
| month | TEXT | Month, stored as its first day |
| category | TEXT | Fund category |
| net_inflow_crore | REAL | Net money into the category, INR crore |

## fact_folio_count
Source: 06_industry_folio_count

| Column | Type | Definition |
|---|---|---|
| month | TEXT | Month, stored as its first day |
| total_folios_crore | REAL | All investor folios, crore |
| equity_folios_crore | REAL | Equity folios, crore |
| debt_folios_crore | REAL | Debt folios, crore |
| hybrid_folios_crore | REAL | Hybrid folios, crore |
| others_folios_crore | REAL | Other folios, crore |

## fact_performance
Source: 07_scheme_performance

| Column | Type | Definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme code |
| return_1yr_pct | REAL | 1-year return, % |
| return_3yr_pct | REAL | 3-year return, % (as given in source) |
| return_5yr_pct | REAL | 5-year return, % (as given in source) |
| benchmark_3yr_pct | REAL | Benchmark 3-year return, % |
| alpha | REAL | Return above benchmark after adjusting for risk |
| beta | REAL | Sensitivity to the market |
| sharpe_ratio | REAL | Return per unit of total risk |
| sortino_ratio | REAL | Return per unit of downside risk |
| std_dev_ann_pct | REAL | Annualised volatility, % |
| max_drawdown_pct | REAL | Largest fall from a peak, % |
| aum_crore | REAL | Assets under management, INR crore |
| expense_ratio_pct | REAL | Annual fund expense, % of assets |
| morningstar_rating | INTEGER | Star rating |
| risk_grade | TEXT | Risk grade |
| anomaly_flag | INTEGER | 1 if a check flagged the row |
| anomaly_reason | TEXT | Why the row was flagged |

## fact_transactions
Source: 08_investor_transactions

| Column | Type | Definition |
|---|---|---|
| transaction_id | INTEGER | Row ID added during cleaning |
| investor_id | TEXT | Investor identifier |
| transaction_date | TEXT | Date of transaction |
| amfi_code | INTEGER | AMFI scheme code |
| transaction_type | TEXT | SIP, Lumpsum or Redemption |
| amount_inr | REAL | Transaction amount, INR |
| state | TEXT | Investor state |
| city | TEXT | Investor city |
| city_tier | TEXT | City tier code as given in source (T30/B30) |
| age_group | TEXT | Investor age band |
| gender | TEXT | Investor gender |
| annual_income_lakh | REAL | Annual income, INR lakh |
| payment_mode | TEXT | Payment method |
| kyc_status | TEXT | Verified or Pending |

## fact_holdings
Source: 09_portfolio_holdings

| Column | Type | Definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme code |
| stock_symbol | TEXT | Stock ticker |
| stock_name | TEXT | Company name |
| sector | TEXT | Company sector |
| weight_pct | REAL | Share of the portfolio, % |
| market_value_cr | REAL | Holding value, INR crore |
| current_price_inr | REAL | Share price, INR |
| portfolio_date | TEXT | Date of holdings |

## fact_benchmark
Source: 10_benchmark_indices

| Column | Type | Definition |
|---|---|---|
| date | TEXT | Calendar date |
| index_name | TEXT | Benchmark index |
| close_value | REAL | Index closing value |

## dim_date
Source: derived from all date columns

| Column | Type | Definition |
|---|---|---|
| date | TEXT | Calendar date |
| year | INTEGER | Year |
| quarter | INTEGER | Quarter (1-4) |
| month | INTEGER | Month number (1-12) |
| month_name | TEXT | Month name |
| day | INTEGER | Day of month |
| weekday | TEXT | Day of week |
| is_weekend | INTEGER | 1 if Saturday or Sunday |
