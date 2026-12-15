\pset pager off
\echo PostgreSQL. Опубликованные образцы в каталоге
SELECT count(*) AS published_remains FROM remains WHERE status = 'published';

\echo Запрос страницы 1 при содержании C-14 от 195 pMC
\echo С индексом
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, carbon_14_pmc, title
FROM remains
WHERE status = 'published' AND carbon_14_pmc >= 195
ORDER BY carbon_14_pmc, id LIMIT 12 OFFSET 0;

\echo Без индекса. После проверки изменение автоматически отменяется
BEGIN;
DROP INDEX ix_remains_published_carbon_id;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, carbon_14_pmc, title
FROM remains
WHERE status = 'published' AND carbon_14_pmc >= 195
ORDER BY carbon_14_pmc, id LIMIT 12 OFFSET 0;
ROLLBACK;
