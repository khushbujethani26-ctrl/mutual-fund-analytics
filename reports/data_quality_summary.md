# Data quality summary

Files loaded: 10

## 01_fund_master.csv
- rows x columns: 40 x 15
- no issues found by automated checks

## 02_nav_history.csv
- rows x columns: 46000 x 3
- no issues found by automated checks

## 03_aum_by_fund_house.csv
- rows x columns: 90 x 5
- no issues found by automated checks

## 04_monthly_sip_inflows.csv
- rows x columns: 48 x 6
- yoy_growth_pct: 12 missing values

## 05_category_inflows.csv
- rows x columns: 144 x 3
- no issues found by automated checks

## 06_industry_folio_count.csv
- rows x columns: 21 x 6
- no issues found by automated checks

## 07_scheme_performance.csv
- rows x columns: 40 x 19
- no issues found by automated checks

## 08_investor_transactions.csv
- rows x columns: 32778 x 13
- no issues found by automated checks

## 09_portfolio_holdings.csv
- rows x columns: 322 x 8
- no issues found by automated checks

## 10_benchmark_indices.csv
- rows x columns: 8050 x 3
- no issues found by automated checks

## AMFI code validation
- codes in fund_master: 40
- codes in nav_history: 40
- in fund_master but missing from nav_history: 0 []
- in nav_history but not in fund_master: 0 []
- duplicated codes in fund_master: 0
- result: PASS
