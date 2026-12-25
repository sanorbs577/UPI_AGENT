-- BRONZE: raw copy of source files + load metadata. No business logic.
CREATE OR REFRESH STREAMING TABLE bronze_agg_transactions
COMMENT 'Raw quarterly UPI transactions by category (PhonePe Pulse). Loaded as-is with file metadata.'
AS SELECT
  *,
  current_timestamp()   AS _load_ts,
  _metadata.file_path   AS _source_file
FROM STREAM read_files(
  '/Volumes/workspace/upi/raw/agg_transactions/',
  format => 'parquet'
);

CREATE OR REFRESH STREAMING TABLE bronze_monthly_volumes
COMMENT 'Raw NPCI monthly UPI volume and value. Loaded as-is; the date column is cast to TIMESTAMP only for Delta compatibility.'
AS SELECT
  year,
  month,
  CAST(date AS TIMESTAMP) AS date,
  transaction_volume_billions,
  transaction_value_lakh_crores,
  transaction_value_trillions_inr,
  source,
  ingested_at,
  mom_volume_growth,
  yoy_volume_growth,
  avg_transaction_value_inr,
  _rescued_data,
  current_timestamp()  AS _load_ts,
  _metadata.file_path  AS _source_file
FROM STREAM read_files(
  '/Volumes/workspace/upi/raw/monthly_volumes/',
  format => 'parquet'
);