-- Product codes start with five digits. Exclude postage, fees, gifts and adjustments.
-- December 2011 has only nine days. Keep twelve full calendar months.
CREATE TEMP TABLE goods AS
SELECT invoice, sku, label, customer, country, day,
       substr(day,1,7) AS month, pence,
       CASE WHEN pence>0 THEN pence ELSE 0 END AS sale,
       CASE WHEN pence<0 THEN -pence ELSE 0 END AS credit
FROM lines
WHERE sku GLOB '[0-9][0-9][0-9][0-9][0-9]*'
  AND day>='2010-12-01' AND day<'2011-12-01'
  AND ((invoice LIKE 'C%' AND qty<0 AND pence<0)
    OR (invoice NOT LIKE 'C%' AND qty>0 AND pence>0));

-- Pool countries before counting customers. A buyer can use several markets.
CREATE TEMP VIEW markets AS
SELECT country AS market, * FROM goods UNION ALL SELECT 'All' AS market, * FROM goods;

CREATE TEMP TABLE monthly AS
SELECT market, month, SUM(sale) AS gross, SUM(credit) AS credits,
       SUM(pence) AS net, COUNT(DISTINCT CASE WHEN sale>0 THEN invoice END) AS orders,
       COUNT(DISTINCT CASE WHEN sale>0 THEN customer END) AS buyers,
       SUM(CASE WHEN customer IS NULL THEN sale ELSE 0 END) AS anonymous
FROM markets GROUP BY market,month;

CREATE TEMP VIEW best_sellers AS
WITH sales AS (
  SELECT market, month, sku, MAX(label) AS name, SUM(pence) AS net
  FROM markets GROUP BY market,month,sku HAVING SUM(pence)>0
), ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY market,month ORDER BY net DESC,sku) AS rank
  FROM sales
)
SELECT market,month,sku,name,net FROM ranked WHERE rank<=5 ORDER BY market,month,rank;

-- First positive order observed in this window and market, regardless of later cancellations.
CREATE TEMP VIEW cohorts AS
WITH visits AS (
  SELECT DISTINCT market,customer,month FROM markets WHERE customer IS NOT NULL AND sale>0
), activity AS (
  SELECT market,customer,month,
         MIN(month) OVER (PARTITION BY market,customer) AS cohort FROM visits
)
SELECT market,cohort,month,COUNT(*) AS active
FROM activity GROUP BY market,cohort,month;

CREATE TEMP VIEW calendar_sales AS
SELECT market,day,SUM(pence) AS net, SUM(sale) AS gross, SUM(credit) AS credits,
       COUNT(DISTINCT CASE WHEN sale>0 THEN invoice END) AS orders
FROM markets GROUP BY market,day;
