WITH precios AS (
  SELECT a.asset_code, SUM(a.usd_amount)/NULLIF(SUM(a.asset_amount),0) AS usd_price
  FROM `lulubitapp.holdings.customer_asset_snapshot` a
  JOIN `lulubitapp.holdings.customer_snapshot` s ON s.snapshot_id = a.snapshot_id
  WHERE s.timestamp >= DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 2 DAY)
    AND a.asset_amount > 0 AND a.usd_amount > 0
  GROUP BY 1
),
tx AS (
  SELECT transaction_id, MIN(created_at) AS created_at, COUNT(*) AS movs, COUNTIF(amount < 0) AS neg,
         MAX(IF(amount < 0, asset, NULL)) AS asset_out, MAX(IF(amount < 0, -amount, NULL)) AS amount_out,
         MAX(IF(amount > 0, asset, NULL)) AS asset_in,  MAX(IF(amount > 0, amount, NULL)) AS amount_in
  FROM `lulubitapp.business_ledger.ledger_movement`
  GROUP BY 1
),
trades AS (
  SELECT FORMAT_DATE('%Y-%m', DATE(t.created_at)) AS mes,
    CASE WHEN t.asset_out = 'USD' THEN 'BUY' WHEN t.asset_in = 'USD' THEN 'SELL' ELSE 'SWAP' END AS tipo,
    COALESCE(IF(t.asset_out = 'USD', t.amount_out, NULL), IF(t.asset_in = 'USD', t.amount_in, NULL), t.amount_out * p.usd_price) AS usd
  FROM tx t LEFT JOIN precios p ON p.asset_code = t.asset_out
  WHERE t.movs = 2 AND t.neg = 1
    AND DATE(t.created_at) >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH), MONTH)
)
SELECT mes, tipo, COUNT(*) AS ops, ROUND(SUM(usd),2) AS usd
FROM trades GROUP BY 1,2 ORDER BY 1,2
