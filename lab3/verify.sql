-- ЛР3: проверочные запросы
-- 1. Список CI
SELECT * FROM ci;

-- 2. Все атрибуты
SELECT * FROM ci_attributes;

-- 3. Сводка по CI (для отчета)
SELECT ci.name, a.attribute_name, a.attribute_value, a.source, a.collected_at
FROM ci JOIN ci_attributes a ON ci.ci_id = a.ci_id
ORDER BY ci.name, a.attribute_name;

-- 4. Контроль дубликатов: пустой результат = дубликатов нет
SELECT ci_id, attribute_name, COUNT(*) FROM ci_attributes
GROUP BY ci_id, attribute_name HAVING COUNT(*) > 1;

-- 5. Количество CI (не должно расти при повторном запуске)
SELECT COUNT(*) AS ci_count FROM ci;
