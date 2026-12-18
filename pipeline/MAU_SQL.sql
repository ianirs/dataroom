-- MAU by month and market (feeds bq.json mau_mkt = mau_all, mau_tx_mkt = mau_tx)
WITH tx AS (SELECT FORMAT_DATE('%Y-%m', DATE(created_date)) AS m, customer_id FROM `lulubitapp.ledger.ledger_transaction` WHERE DATE(created_date) >= '2025-06-01' GROUP BY 1,2),
eom AS (SELECT FORMAT_DATE('%Y-%m', d) AS m, MAX(d) AS d FROM (SELECT DISTINCT DATE(timestamp) AS d FROM `lulubitapp.holdings.customer_snapshot` WHERE timestamp >= '2025-06-01') GROUP BY 1),
hold AS (
  SELECT e.m, s.customer_id FROM `lulubitapp.holdings.customer_snapshot` s JOIN eom e ON DATE(s.timestamp) = e.d
  JOIN `lulubitapp.holdings.customer_asset_snapshot` a ON a.snapshot_id = s.snapshot_id
  GROUP BY 1,2, s.snapshot_id HAVING SUM(a.usd_amount) >= 1),
u AS (SELECT m, customer_id, 'tx' AS src FROM tx UNION ALL SELECT m, customer_id, 'hold' FROM hold),
j AS (SELECT u.m, u.customer_id, u.src, IFNULL(c.market_code,'?') AS mkt, c.status FROM u JOIN `lulubitapp.customers.customer` c ON c.id = u.customer_id)
SELECT m, mkt, COUNT(DISTINCT IF(src='tx', customer_id, NULL)) AS mau_tx, COUNT(DISTINCT IF(status='A', customer_id, NULL)) AS mau_all
FROM j GROUP BY 1,2 ORDER BY 1,2
-- note: for the current month the last snapshot is "today", so MAU TX+Holders is month-to-date
