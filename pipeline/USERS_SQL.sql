-- registered users at each month end, by market (feeds bq.json users_mkt)
WITH c AS (SELECT IFNULL(market_code,'?') AS mkt, DATE(COALESCE(registration_date, created_date)) AS d FROM `lulubitapp.customers.customer`),
m AS (SELECT LAST_DAY(DATE_ADD(DATE '2024-01-01', INTERVAL n MONTH)) AS me FROM UNNEST(GENERATE_ARRAY(0, 47)) AS n)
SELECT FORMAT_DATE('%Y-%m', me) AS mes, mkt, COUNT(*) AS n FROM m JOIN c ON c.d <= m.me WHERE me <= CURRENT_DATE() GROUP BY 1,2 ORDER BY 1,2
