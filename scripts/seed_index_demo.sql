BEGIN;
SELECT pg_advisory_xact_lock(861320);
INSERT INTO researchers (username, full_name, password)
VALUES ('index_demo', 'Каталог для проверки индекса', '!')
ON CONFLICT (username) DO NOTHING;

WITH samples AS (
    SELECT n,
           (ARRAY['Древесный уголь', 'Кости', 'Ракушки', 'Древесина'])[(n - 1) % 4 + 1] AS material,
           (ARRAY['charcoal.png', 'bones.jpg', 'shells.jpg', 'wood.jpg'])[(n - 1) % 4 + 1] AS image,
           (ARRAY['charcoal-video.mp4', 'bones-video.mp4', 'shells-video.mp4', 'wood-video.mp4'])[(n - 1) % 4 + 1] AS video
    FROM generate_series(1, 120000) AS n
)
INSERT INTO remains (
    title, description, status, image_url, video_url,
    analysis_time_days, carbon_14_pmc, creator_id, published_at
)
SELECT s.material || ' №' || s.n,
       'Демонстрационный образец для радиоуглеродного датирования.',
       'published', '/remains/' || s.image, '/remains/' || s.video,
       7 + s.n % 15, ((s.n * 137) % 200001)::numeric / 1000, r.id,
       CURRENT_TIMESTAMP
FROM samples AS s
CROSS JOIN researchers AS r
LEFT JOIN remains AS existing ON existing.creator_id = r.id AND existing.title = s.material || ' №' || s.n
WHERE r.username = 'index_demo' AND existing.id IS NULL;
COMMIT;
ANALYZE remains;
