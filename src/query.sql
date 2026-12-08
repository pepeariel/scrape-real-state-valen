SELECT 
  COUNT(DISTINCT CASE WHEN url ILIKE '%florianopolis%' THEN id END) AS florianopolis_count,
  COUNT(DISTINCT id) AS total_count
FROM properties
WHERE DATE(scraped_at) IN (SELECT DATE(MAX(scraped_at)) FROM properties)
;

SELECT url
FROM properties
WHERE url NOT ILIKE '%florianopolis%'
AND DATE(scraped_at) IN (SELECT DATE(MAX(scraped_at)) FROM properties)
;

WITH deduped AS (
  SELECT *,
    ROW_NUMBER() OVER (PARTITION BY url ORDER BY scraped_at DESC) AS rn
  FROM properties
)
SELECT 
  CASE 
    WHEN url ILIKE '%florianopolis%' THEN 'florianopolis' 
    WHEN url ILIKE '%balneario-camboriu%' THEN 'balneario-camboriu' 
    WHEN url ILIKE '%blumenau%' THEN 'blumenau' 
    WHEN url ILIKE '%joinville%' THEN 'joinville' 
    WHEN url ILIKE '%itapema%' THEN 'itapema' 
    ELSE 'other' END AS city,
    bedrooms,
    AVG(price) AS avg_price,
    COUNT(*) AS total_properties
FROM deduped
WHERE rn = 1
GROUP BY 1,2
ORDER BY 1,2
;

