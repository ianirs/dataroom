WITH reservas AS (
  SELECT SAFE_CAST(SPLIT(reference, ':')[SAFE_OFFSET(1)] AS INT64) AS order_id, MIN(created_at) AS order_created_at
  FROM `lulubitapp.business_ledger.balance_reservation` WHERE reference LIKE 'orderId:%' GROUP BY 1
),
bo AS (
  SELECT o.id, o.amount, o.asset, r.order_created_at, ROW_NUMBER() OVER (PARTITION BY o.id ORDER BY r.order_id DESC) AS rn
  FROM `lulubitapp.business_operation.charge_order` o
  LEFT JOIN reservas r ON r.order_id < o.id AND o.id - r.order_id <= 3
  WHERE o.asset IN ('USD','USDT','USDC','DAI')
)
SELECT FORMAT_DATE('%Y-%m', DATE(order_created_at)) AS mes, COUNT(*) AS cargos, ROUND(SUM(amount),2) AS monto_usd
FROM bo WHERE rn = 1 AND order_created_at IS NOT NULL AND DATE(order_created_at) >= DATE '2025-06-01'
GROUP BY 1 ORDER BY 1
