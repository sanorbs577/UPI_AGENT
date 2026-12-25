-- GOLD 1: quarterly category mart with share and YoY growth.
CREATE OR REFRESH MATERIALIZED VIEW gold_quarterly_category
COMMENT 'Quarterly UPI transactions by category: counts, value, ticket size, share of quarter and year-on-year growth.'
AS
WITH q AS (
  SELECT year, quarter, quarter_start, category,
         SUM(transaction_count)  AS txn_count,
         SUM(transaction_amount) AS txn_value_inr
  FROM silver_agg_transactions
  GROUP BY year, quarter, quarter_start, category
)
SELECT
  cur.year, cur.quarter, cur.quarter_start, cur.category,
  cur.txn_count,
  cur.txn_value_inr,
  cur.txn_value_inr / NULLIF(cur.txn_count, 0)                         AS avg_ticket_size_inr,
  cur.txn_count / SUM(cur.txn_count) OVER (PARTITION BY cur.quarter_start) AS share_of_quarter_count,
  cur.txn_count / NULLIF(prev.txn_count, 0) - 1                        AS txn_count_yoy,
  cur.txn_value_inr / NULLIF(prev.txn_value_inr, 0) - 1                AS txn_value_yoy
FROM q cur
LEFT JOIN q prev
  ON cur.category = prev.category
 AND cur.year = prev.year + 1
 AND cur.quarter = prev.quarter;


-- GOLD 2: monthly national trend with recomputed growth and moving average.
CREATE OR REFRESH MATERIALIZED VIEW gold_monthly_upi
COMMENT 'Monthly national UPI volume (billions) and value (INR trillions) with ticket size, MoM and YoY growth, and 3-month moving average.'
AS
SELECT
  month_start, year, month, fiscal_year,
  volume_billions,
  value_trillions_inr,
  value_trillions_inr * 1000 / volume_billions                           AS avg_ticket_size_inr,
  volume_billions / LAG(volume_billions, 1) OVER (ORDER BY month_start) - 1   AS volume_mom,
  volume_billions / LAG(volume_billions, 12) OVER (ORDER BY month_start) - 1  AS volume_yoy,
  value_trillions_inr / LAG(value_trillions_inr, 12) OVER (ORDER BY month_start) - 1 AS value_yoy,
  AVG(volume_billions) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS volume_3m_avg
FROM silver_monthly_volumes;


-- GOLD 3: fiscal-year rollup for headline numbers.
CREATE OR REFRESH MATERIALIZED VIEW gold_fiscal_year_summary
COMMENT 'Indian fiscal-year totals of UPI volume and value with growth versus the previous fiscal year. Only full 12-month years are flagged complete.'
AS
WITH fy AS (
  SELECT fiscal_year,
         SUM(volume_billions)      AS volume_billions,
         SUM(value_trillions_inr)  AS value_trillions_inr,
         COUNT(*)                  AS months_covered
  FROM silver_monthly_volumes
  GROUP BY fiscal_year
)
SELECT
  fiscal_year, volume_billions, value_trillions_inr, months_covered,
  months_covered = 12 AS is_complete_year,
  volume_billions / LAG(volume_billions) OVER (ORDER BY fiscal_year) - 1 AS volume_growth_vs_prev_fy
FROM fy;