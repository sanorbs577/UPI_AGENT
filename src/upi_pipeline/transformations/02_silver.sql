-- SILVER: typed, cleaned, deduplicated, quality-checked.
CREATE OR REFRESH MATERIALIZED VIEW silver_agg_transactions (
  CONSTRAINT valid_year   EXPECT (year BETWEEN 2018 AND 2025) ON VIOLATION DROP ROW,
  CONSTRAINT valid_qtr    EXPECT (quarter BETWEEN 1 AND 4)    ON VIOLATION DROP ROW,
  CONSTRAINT has_category EXPECT (category IS NOT NULL)       ON VIOLATION DROP ROW,
  CONSTRAINT nonneg_count EXPECT (transaction_count >= 0)     ON VIOLATION DROP ROW,
  CONSTRAINT nonneg_amt   EXPECT (transaction_amount >= 0)    ON VIOLATION DROP ROW
)
COMMENT 'Cleaned quarterly UPI transactions by category and instrument. One row per quarter, category and instrument type.'
AS
SELECT
  CAST(year AS INT)                         AS year,
  CAST(quarter AS INT)                      AS quarter,
  make_date(CAST(year AS INT), (CAST(quarter AS INT) - 1) * 3 + 1, 1) AS quarter_start,
  TRIM(category)                            AS category,
  TRIM(COALESCE(instrument_type, 'UNKNOWN')) AS instrument_type,
  MAX(transaction_count)                    AS transaction_count,
  MAX(transaction_amount)                   AS transaction_amount
FROM bronze_agg_transactions
GROUP BY year, quarter, TRIM(category), TRIM(COALESCE(instrument_type, 'UNKNOWN'));


CREATE OR REFRESH MATERIALIZED VIEW silver_monthly_volumes (
  CONSTRAINT valid_month   EXPECT (month BETWEEN 1 AND 12)          ON VIOLATION DROP ROW,
  CONSTRAINT has_date      EXPECT (month_start IS NOT NULL)         ON VIOLATION DROP ROW,
  CONSTRAINT positive_vol  EXPECT (volume_billions > 0)             ON VIOLATION DROP ROW,
  CONSTRAINT positive_val  EXPECT (value_trillions_inr > 0)         ON VIOLATION DROP ROW
)
COMMENT 'Cleaned NPCI monthly UPI volume and value with Indian fiscal year. One row per month.'
AS
SELECT
  CAST(year AS INT)                          AS year,
  CAST(month AS INT)                         AS month,
  CAST(date AS DATE)                         AS month_start,
  CASE WHEN CAST(month AS INT) >= 4 THEN CAST(year AS INT) + 1
       ELSE CAST(year AS INT) END            AS fiscal_year,
  MAX(transaction_volume_billions)           AS volume_billions,
  MAX(transaction_value_trillions_inr)       AS value_trillions_inr
FROM bronze_monthly_volumes
GROUP BY year, month, CAST(date AS DATE);