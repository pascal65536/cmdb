-- ЛР3: учебная CMDB на SQLite
-- Таблица CI (конфигурационные единицы)
CREATE TABLE IF NOT EXISTS ci (
    ci_id       TEXT PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    type        TEXT NOT NULL,
    role        TEXT,
    owner       TEXT,
    criticality TEXT,
    status      TEXT
);

-- Таблица технических атрибутов CI
CREATE TABLE IF NOT EXISTS ci_attributes (
    ci_id            TEXT NOT NULL,
    attribute_name   TEXT NOT NULL,
    attribute_value  TEXT,
    source           TEXT,
    collected_at     TEXT,
    PRIMARY KEY (ci_id, attribute_name),
    FOREIGN KEY (ci_id) REFERENCES ci(ci_id)
);
