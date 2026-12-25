-- Q1. Whole history: sales and average price by region, year and property type
SELECT g.region_name, f.date_key / 10000 AS sale_year, p.property_type_name, COUNT(*) AS sales, AVG(CONVERT(bigint, f.price_gbp)) AS average_price
FROM {T} f
JOIN dw.dim_geography g ON g.geography_key = f.geography_key
JOIN dw.dim_property_type p ON p.property_type_key = f.property_type_key
WHERE f.date_key < 20260101
GROUP BY g.region_name, f.date_key / 10000, p.property_type_name
ORDER BY g.region_name, sale_year, p.property_type_name;
GO
-- Q2. Median price by region and property type in 2024
SELECT DISTINCT g.region_name, p.property_type_name,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.price_gbp) OVER (PARTITION BY g.region_name, p.property_type_name) AS median_price
FROM {T} f
JOIN dw.dim_geography g ON g.geography_key = f.geography_key
JOIN dw.dim_property_type p ON p.property_type_key = f.property_type_key
WHERE f.date_key BETWEEN 20240101 AND 20241231
ORDER BY g.region_name, p.property_type_name;
GO
-- Q3. One authority (Manchester): sales and average price by month and property type
SELECT d.year_month, p.property_type_name, COUNT(*) AS sales, AVG(CONVERT(bigint, f.price_gbp)) AS average_price
FROM {T} f
JOIN dw.dim_geography g ON g.geography_key = f.geography_key
JOIN dw.dim_date d ON d.date_key = f.date_key
JOIN dw.dim_property_type p ON p.property_type_key = f.property_type_key
WHERE g.geography_code = 'E08000003'
GROUP BY d.year_month, p.property_type_name
ORDER BY d.year_month, p.property_type_name;
GO
-- Q4. New-build share and average prices by region and year
SELECT g.region_name, f.date_key / 10000 AS sale_year, COUNT(*) AS sales, SUM(CONVERT(int, t.is_new_build)) AS new_builds,
       AVG(CASE WHEN t.is_new_build = 1 THEN CONVERT(bigint, f.price_gbp) END) AS new_average,
       AVG(CASE WHEN t.is_new_build = 0 THEN CONVERT(bigint, f.price_gbp) END) AS existing_average
FROM {T} f
JOIN dw.dim_geography g ON g.geography_key = f.geography_key
JOIN dw.dim_tenure_newbuild t ON t.tenure_newbuild_key = f.tenure_newbuild_key
GROUP BY g.region_name, f.date_key / 10000
ORDER BY g.region_name, sale_year;
GO
-- Q5. Busiest 20 authorities in the first quarter of 2024
SELECT TOP (20) g.geography_name, COUNT(*) AS sales, SUM(CONVERT(bigint, f.price_gbp)) AS total_value
FROM {T} f
JOIN dw.dim_geography g ON g.geography_key = f.geography_key
WHERE f.date_key BETWEEN 20240101 AND 20240331
GROUP BY g.geography_name
ORDER BY sales DESC, g.geography_name;
GO
-- Q6. London flats: sales by year and price band
SELECT f.date_key / 10000 AS sale_year, b.band, COUNT(*) AS sales
FROM {T} f
JOIN dw.dim_geography g ON g.geography_key = f.geography_key
CROSS APPLY (SELECT CASE WHEN f.price_gbp < 250000 THEN '1. under 250k' WHEN f.price_gbp < 500000 THEN '2. 250k-500k'
                         WHEN f.price_gbp < 1000000 THEN '3. 500k-1m' ELSE '4. 1m and over' END) b(band)
WHERE f.property_type_key = 4 AND g.region_name = 'London'
GROUP BY f.date_key / 10000, b.band
ORDER BY sale_year, b.band;
