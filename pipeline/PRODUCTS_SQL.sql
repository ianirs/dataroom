-- Product metrics by month (feeds bq.json products = {mes: {product: {usd, ops, users}}})
-- Products: card (Lulucard spend), xstocks (tokenized stocks buy+sell) + xstocks_aum (holdings), yield (Earn subscriptions),
--           usacct (US account deposits via Bridge), payouts (US account + PIX payouts), onchain (crypto transfers in/out),
--           cards_active (ACTIVE cards in cards.card, current month only). Retail ledger only (business platform has its own section).
WITH mv AS (
  SELECT t.id, t.customer_id, t.transaction_type AS tt, FORMAT_DATE('%Y-%m', DATE(t.created_date)) AS mes, m.currency_code AS cur, ABS(m.amount_LCY) AS usd
  FROM `lulubitapp.ledger.ledger_transaction` t JOIN `lulubitapp.ledger.ledger_movement` m ON m.transaction_id = t.id
  WHERE NOT STARTS_WITH(m.description,'FEE - ') AND DATE(t.created_date) >= DATE '2025-06-01'
),
tx AS (SELECT id, customer_id, tt, mes, MAX(usd) AS usd, MAX(IF(REGEXP_CONTAINS(cur, r'^[A-Z]+x$'), 1, 0)) AS is_xstock FROM mv GROUP BY 1,2,3,4),
ch AS (SELECT reference_id, charge_type FROM `lulubitapp.revenue.charge` WHERE reference_type = 'T' AND charge_type IN ('BRIDGE_DEV_FEE','BRIDGE_PAYOUT_FEE','PIX_PAYOUT_FEE')),
rows_ AS (
  SELECT mes, 'card' AS product, usd, customer_id FROM tx WHERE tt = 'CARD'
  UNION ALL SELECT mes, 'xstocks', usd, customer_id FROM tx WHERE tt IN ('BUY','SELL') AND is_xstock = 1
  UNION ALL SELECT mes, 'yield', usd, customer_id FROM tx WHERE tt = 'INV_SUBS'
  UNION ALL SELECT t.mes, 'usacct', t.usd, t.customer_id FROM tx t JOIN ch ON ch.reference_id = t.id AND ch.charge_type = 'BRIDGE_DEV_FEE'
  UNION ALL SELECT t.mes, 'payouts', t.usd, t.customer_id FROM tx t JOIN ch ON ch.reference_id = t.id AND ch.charge_type IN ('BRIDGE_PAYOUT_FEE','PIX_PAYOUT_FEE')
  UNION ALL SELECT mes, 'onchain', usd, customer_id FROM tx WHERE tt IN ('CRPI','CRPO')
),
agg AS (SELECT mes, product, ROUND(SUM(usd),2) AS usd, COUNT(*) AS ops, COUNT(DISTINCT customer_id) AS users FROM rows_ GROUP BY 1,2),
-- xStocks AUM: USD value of tokenized-stock holdings at the last snapshot of each month (yield positions are not in the holdings snapshot)
eom AS (SELECT FORMAT_DATE('%Y-%m', d) AS mes, MAX(d) AS d FROM (SELECT DISTINCT DATE(timestamp) AS d FROM `lulubitapp.holdings.customer_snapshot` WHERE timestamp >= '2025-06-01') GROUP BY 1),
aum AS (
  SELECT e.mes, 'xstocks_aum' AS product, ROUND(SUM(a.usd_amount),2) AS usd, 0 AS ops, COUNT(DISTINCT s.customer_id) AS users
  FROM `lulubitapp.holdings.customer_snapshot` s JOIN eom e ON DATE(s.timestamp) = e.d
  JOIN `lulubitapp.holdings.customer_asset_snapshot` a ON a.snapshot_id = s.snapshot_id
  WHERE REGEXP_CONTAINS(a.asset_code, r'^[A-Z]+x$') AND a.usd_amount >= 1
  GROUP BY 1
)
cards AS (SELECT FORMAT_DATE('%Y-%m', CURRENT_DATE()) AS mes, 'cards_active' AS product, 0 AS usd, 0 AS ops, COUNT(*) AS users FROM `lulubitapp.cards.card` WHERE status = 'ACTIVE')
SELECT * FROM agg UNION ALL SELECT * FROM aum UNION ALL SELECT * FROM cards ORDER BY mes, product
