WITH ops AS (
  SELECT t.id, t.transaction_type AS tipo, FORMAT_DATE('%Y-%m', DATE(t.created_date)) AS mes,
         MAX(ABS(m.amount_LCY)) AS usd
  FROM `lulubitapp.ledger.ledger_transaction` t
  JOIN `lulubitapp.ledger.ledger_movement` m ON m.transaction_id = t.id
  WHERE t.transaction_type IN ('BUY','SELL','SWAP','CARD')
    AND NOT STARTS_WITH(m.description,'FEE - ')
    AND DATE(t.created_date) >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH), MONTH)
  GROUP BY 1,2,3
)
SELECT mes, tipo, COUNT(*) AS ops, ROUND(SUM(usd),2) AS usd
FROM ops GROUP BY 1,2 ORDER BY 1,2
