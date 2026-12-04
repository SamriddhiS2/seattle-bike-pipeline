-- Run in Athena: workgroup = bike-pipeline-wg, database = bike_analytics

-- 1. Average daily riders per year (COVID dip and recovery)
SELECT year,
       ROUND(AVG(total)) AS avg_daily_riders,
       COUNT(*)          AS days
FROM daily_counts
GROUP BY year
ORDER BY year;

-- 2. Busiest month of each year
SELECT year, month, monthly_riders
FROM (
    SELECT year,
           month("date")  AS month,
           SUM(total)   AS monthly_riders,
           RANK() OVER (PARTITION BY year ORDER BY SUM(total) DESC) AS rnk
    FROM daily_counts
    GROUP BY year, month("date")
)
WHERE rnk = 1
ORDER BY year;

-- 3. Weekday vs weekend: how commute-driven is the bridge?
SELECT CASE WHEN day_of_week("date") IN (6, 7) THEN 'weekend' ELSE 'weekday' END AS day_type,
       ROUND(AVG(total)) AS avg_daily_riders
FROM daily_counts
WHERE year >= 2022
GROUP BY 1;

-- 4. Direction split: east vs west sidewalk share
SELECT year,
       ROUND(100.0 * SUM(fremont_bridge_sidewalks_south_of_n_34th_st_cyclist_east_sidewalk) / SUM(total), 1) AS east_pct
FROM daily_counts
GROUP BY year
ORDER BY year;

-- 5. Top 10 busiest days ever
SELECT "date", total
FROM daily_counts
ORDER BY total DESC
LIMIT 10;
