-- SQLite schema (normalizado) para armazenar TODOS os valores extraídos do MPFM
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS mpfm_values (
  id INTEGER PRIMARY KEY AUTOINCREMENT,

  -- origem/controle
  source_file TEXT NOT NULL,
  source_sha256 TEXT,
  report_type TEXT NOT NULL,          -- Topside MPFM | Subsea MPFM
  granularity TEXT NOT NULL,          -- daily | hourly
  report_datetime TEXT,              -- timestamp no header do PDF
  period_start TEXT NOT NULL,         -- ISO datetime
  period_end   TEXT NOT NULL,         -- ISO datetime
  production_date TEXT NOT NULL,      -- ISO date (YYYY-MM-DD)
  hour_index INTEGER,                -- 0..23 (somente hourly)

  -- localização/organização
  page INTEGER,
  section_type TEXT NOT NULL,         -- INDIVIDUAL | TOTAL | VIRTUAL | TOTALIZER
  asset_name TEXT NOT NULL,           -- ex.: "Riser P5" | "PE_4" | "North - Topside MPFM"
  asset_tag  TEXT,                    -- ex.: 13FT0367 | 18FT1506 (quando existir)
  section_header TEXT NOT NULL,       -- ex.: "Production Previous Day"
  section_group TEXT NOT NULL,        -- production | flow_averages

  -- dados
  metric_name TEXT NOT NULL,          -- ex.: "MPFM corrected mass"
  unit TEXT NOT NULL,                 -- ex.: "t", "Sm³", "barg", "°C", "kg/m³"
  column_name TEXT NOT NULL,          -- Gas | Oil | HC | Water | Total | Meter
  value_num REAL,                     -- somente quando numérico
  value_raw TEXT NOT NULL,            -- token original (inclui "-", "")
  value_kind TEXT NOT NULL            -- number | dash_null | blank_null
);

CREATE INDEX IF NOT EXISTS idx_mpfm_prod_date ON mpfm_values(production_date);
CREATE INDEX IF NOT EXISTS idx_mpfm_asset ON mpfm_values(report_type, asset_tag, production_date);
CREATE INDEX IF NOT EXISTS idx_mpfm_metric ON mpfm_values(metric_name, unit, column_name);
CREATE INDEX IF NOT EXISTS idx_mpfm_gran ON mpfm_values(granularity, production_date, hour_index);

