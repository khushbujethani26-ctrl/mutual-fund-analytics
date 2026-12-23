-- Bluestock Mutual Fund Analytics: 10 analytical queries (SQLite)
-- Database: bluestock_mf.db   Schema: sql/schema.sql

-- Q1. Top 5 funds by AUM
SELECT f.scheme_name,
       f.fund_house,
       f.sub_category,
       p.aum_crore
FROM fact_performance AS p
JOIN dim_fund AS f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Q2. Average NAV per month for each fund (only real NAV days, forward-filled days excluded)
SELECT f.scheme_name,
       d.year_month,
       ROUND(AVG(n.nav), 4) AS avg_nav,
       COUNT(*)             AS nav_days
FROM fact_nav AS n
JOIN dim_fund AS f ON f.amfi_code = n.amfi_code
JOIN dim_date AS d ON d.date_key  = n.date_key
WHERE n.is_forward_filled = 0
GROUP BY f.amfi_code, d.year_month
ORDER BY f.scheme_name, d.year_month;

-- Q3. SIP year-on-year growth, recomputed from monthly inflows and compared with the file's own figure
WITH lagged AS (
    SELECT year_month,
           sip_inflow_crore,
           yoy_growth_pct AS reported_yoy_pct,
           LAG(sip_inflow_crore, 12) OVER (ORDER BY year_month) AS inflow_12m_ago
    FROM fact_sip_inflows
)
SELECT year_month,
       sip_inflow_crore,
       inflow_12m_ago,
       ROUND((sip_inflow_crore * 1.0 / inflow_12m_ago - 1) * 100, 2) AS yoy_growth_pct_calc,
       reported_yoy_pct
FROM lagged
ORDER BY year_month;

-- Q4. Transactions by state: counts, money in, money out and net
SELECT state,
       COUNT(*)                                                                   AS transactions,
       COUNT(DISTINCT investor_id)                                                AS investors,
       SUM(CASE WHEN transaction_type IN ('SIP', 'Lumpsum') THEN amount_inr END)  AS invested_inr,
       SUM(CASE WHEN transaction_type = 'Redemption' THEN amount_inr END)         AS redeemed_inr,
       SUM(CASE WHEN transaction_type = 'Redemption' THEN -amount_inr ELSE amount_inr END) AS net_inflow_inr
FROM fact_transactions
GROUP BY state
ORDER BY invested_inr DESC;

-- Q5. Funds with expense ratio below 1%
SELECT scheme_name,
       fund_house,
       plan,
       sub_category,
       expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1
ORDER BY expense_ratio_pct, scheme_name;

-- Q6. Direct versus Regular plans: average expense ratio and 3-year return, equity funds only
SELECT f.plan,
       COUNT(*)                          AS funds,
       ROUND(AVG(f.expense_ratio_pct), 2) AS avg_expense_ratio_pct,
       ROUND(AVG(p.return_3yr_pct), 2)    AS avg_3yr_return_pct
FROM dim_fund AS f
JOIN fact_performance AS p ON p.amfi_code = f.amfi_code
WHERE f.category = 'Equity'
GROUP BY f.plan;

-- Q7. Monthly net flow from investor transactions (money in minus redemptions)
SELECT d.year_month,
       SUM(CASE WHEN t.transaction_type IN ('SIP', 'Lumpsum') THEN t.amount_inr ELSE 0 END) AS invested_inr,
       SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr ELSE 0 END)        AS redeemed_inr,
       SUM(CASE WHEN t.transaction_type = 'Redemption' THEN -t.amount_inr ELSE t.amount_inr END) AS net_flow_inr
FROM fact_transactions AS t
JOIN dim_date AS d ON d.date_key = t.date_key
GROUP BY d.year_month
ORDER BY d.year_month;

-- Q8. Share of transactions with Pending KYC, by city tier and transaction type
SELECT city_tier,
       transaction_type,
       COUNT(*) AS transactions,
       SUM(CASE WHEN kyc_status = 'Pending' THEN 1 ELSE 0 END) AS pending,
       ROUND(100.0 * SUM(CASE WHEN kyc_status = 'Pending' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pending_pct
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, transaction_type;

-- Q9. AUM growth by fund house between the first and last snapshot in the file
WITH bounds AS (
    SELECT MIN(date_key) AS first_key, MAX(date_key) AS last_key FROM fact_aum
)
SELECT a_last.fund_house,
       a_first.aum_crore AS aum_first_crore,
       a_last.aum_crore  AS aum_last_crore,
       ROUND((a_last.aum_crore * 1.0 / a_first.aum_crore - 1) * 100, 1) AS growth_pct,
       RANK() OVER (ORDER BY a_last.aum_crore DESC) AS rank_by_latest_aum
FROM bounds AS b
JOIN fact_aum AS a_first ON a_first.date_key = b.first_key
JOIN fact_aum AS a_last  ON a_last.date_key  = b.last_key AND a_last.fund_house = a_first.fund_house
ORDER BY rank_by_latest_aum;

-- Q10. Funds that beat their own 3-year benchmark return, with the size of the gap
SELECT f.scheme_name,
       f.sub_category,
       p.return_3yr_pct,
       p.benchmark_3yr_pct,
       ROUND(p.return_3yr_pct - p.benchmark_3yr_pct, 2) AS excess_return_pct
FROM fact_performance AS p
JOIN dim_fund AS f ON f.amfi_code = p.amfi_code
WHERE p.return_3yr_pct > p.benchmark_3yr_pct
ORDER BY excess_return_pct DESC
LIMIT 15;
