-- 1. Top 5 funds by AUM
SELECT f.scheme_name, p.aum_crore FROM fact_performance p JOIN dim_fund f USING (amfi_code)
ORDER BY p.aum_crore DESC LIMIT 5;

-- 2. Average NAV per fund per month (actual trading days only)
SELECT amfi_code, substr(date,1,7) AS month, ROUND(AVG(nav),2) AS avg_nav
FROM fact_nav WHERE is_filled = 0 GROUP BY amfi_code, month ORDER BY amfi_code, month;

-- 3. SIP year-on-year growth
WITH y AS (SELECT substr(month,1,4) AS year, SUM(sip_inflow_crore) AS total, COUNT(*) AS months
           FROM fact_sip_inflows GROUP BY year)
SELECT year, months, total,
       ROUND(100.0 * (total - LAG(total) OVER (ORDER BY year)) / LAG(total) OVER (ORDER BY year), 2) AS yoy_pct
FROM y ORDER BY year;

-- 4. Transactions by state
SELECT state, COUNT(*) AS transactions, SUM(amount_inr) AS total_amount
FROM fact_transactions GROUP BY state ORDER BY total_amount DESC;

-- 5. Funds with expense ratio below 1%
SELECT scheme_name, expense_ratio_pct FROM dim_fund WHERE expense_ratio_pct < 1 ORDER BY expense_ratio_pct;

-- 6. Top 5 funds by 3-year return
SELECT f.scheme_name, p.return_3yr_pct FROM fact_performance p JOIN dim_fund f USING (amfi_code)
ORDER BY p.return_3yr_pct DESC LIMIT 5;

-- 7. Amount by transaction type
SELECT transaction_type, COUNT(*) AS transactions, SUM(amount_inr) AS total_amount
FROM fact_transactions GROUP BY transaction_type;

-- 8. Latest AUM by fund house
SELECT fund_house, aum_crore FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum) ORDER BY aum_crore DESC;

-- 9. KYC status of investors
SELECT kyc_status, COUNT(DISTINCT investor_id) AS investors FROM fact_transactions GROUP BY kyc_status;

-- 10. Top 5 sectors in portfolio holdings
SELECT sector, ROUND(SUM(market_value_cr),2) AS value_cr FROM fact_holdings
GROUP BY sector ORDER BY value_cr DESC LIMIT 5;
