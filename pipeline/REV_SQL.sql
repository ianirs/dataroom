WITH rc AS (
  SELECT
    DATE_TRUNC(DATE(r.created_at), MONTH) AS mes,
    CASE WHEN c.customer_type = 'B' THEN 'BUSINESS' ELSE 'RETAIL' END AS segmento,
    'revenue.charge' AS fuente,
    r.charge_type AS tipo,
    r.amount AS monto_usd
  FROM `lulubitapp.revenue.charge` r
  JOIN `lulubitapp.customers.customer` c ON c.id = r.customer_id
  WHERE r.charge_type != 'SWAP'
    AND r.amount_currency_code IN ('USD','USDT','USDC','DAI')
    AND r.created_at >= DATETIME_TRUNC(DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 12 MONTH), MONTH)
),
reservas AS (
  SELECT SAFE_CAST(SPLIT(reference, ':')[SAFE_OFFSET(1)] AS INT64) AS order_id,
         MIN(created_at) AS order_created_at
  FROM `lulubitapp.business_ledger.balance_reservation`
  WHERE reference LIKE 'orderId:%'
  GROUP BY 1
),
bo AS (
  SELECT o.id, o.amount, o.asset, r.order_created_at,
         ROW_NUMBER() OVER (PARTITION BY o.id ORDER BY r.order_id DESC) AS rn
  FROM `lulubitapp.business_operation.charge_order` o
  LEFT JOIN reservas r ON r.order_id < o.id AND o.id - r.order_id <= 3
  WHERE o.asset IN ('USD','USDT','USDC','DAI')
),
bo2 AS (
  SELECT
    DATE_TRUNC(DATE(b.order_created_at), MONTH) AS mes,
    'BUSINESS' AS segmento,
    'business_operation.charge_order' AS fuente,
    'CHARGE_ORDER' AS tipo,
    b.amount AS monto_usd
  FROM bo b
  WHERE b.rn = 1 AND b.order_created_at IS NOT NULL
    AND b.order_created_at >= DATETIME_TRUNC(DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 12 MONTH), MONTH)
),
todo AS (SELECT * FROM rc UNION ALL SELECT * FROM bo2)
SELECT FORMAT_DATE('%Y-%m', mes) AS mes, segmento, fuente, tipo,
       COUNT(*) AS cargos, ROUND(SUM(monto_usd), 2) AS monto_usd
FROM todo
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4
