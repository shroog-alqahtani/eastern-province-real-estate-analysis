-- SQL analysis of the cleaned Eastern Province sales table (SQLite).
-- Run by src/03_analyze.py, which loads data/processed/eastern_province_sales.csv
-- into the table `sales` and saves each query's result to outputs/tables/.
-- Each query starts with a "name" comment line giving its output file name.

-- name: q1_transactions_by_year
-- How many deals, and how much money, per year?
SELECT year,
       COUNT(*)                         AS transactions,
       ROUND(SUM(price) / 1e9, 2)       AS total_value_bn_sar
FROM sales
GROUP BY year
ORDER BY year;

-- name: q2_transactions_by_city
-- Which cities drive the market? (2020-2026 Q1)
SELECT city,
       COUNT(*)                                             AS transactions,
       ROUND(SUM(price) / 1e9, 2)                           AS total_value_bn_sar,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM sales), 1) AS share_of_deals_pct
FROM sales
GROUP BY city
ORDER BY transactions DESC;

-- name: q3_class_mix_by_city
-- Residential vs commercial vs agricultural, for the six largest cities
SELECT city,
       class,
       COUNT(*) AS transactions,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY city), 1) AS pct_of_city
FROM sales
WHERE city IN ('Dammam', 'Khobar', 'Hofuf', 'Hafr Al-Batin', 'Jubail', 'Qatif')
GROUP BY city, class
ORDER BY city, transactions DESC;

-- name: q4_quarterly_volume
-- Quarterly deal count for the whole Eastern Province
SELECT quarter,
       COUNT(*) AS transactions
FROM sales
GROUP BY quarter
ORDER BY quarter;

-- name: q5_top_cities_yearly_volume
-- Yearly deal count for the four largest cities
SELECT year, city, COUNT(*) AS transactions
FROM sales
WHERE city IN ('Dammam', 'Khobar', 'Hofuf', 'Hafr Al-Batin')
GROUP BY year, city
ORDER BY year, city;
