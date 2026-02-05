-- LAB REPORTS (Fluidos) - Schema v1
CREATE TABLE IF NOT EXISTS lab_report (
  report_uid TEXT PRIMARY KEY,
  report_class TEXT NOT NULL, -- WELL_TEST | FISCAL_METERING | OTHER
  bulletin_no TEXT NOT NULL UNIQUE,
  report_title TEXT,
  platform TEXT,
  field TEXT,
  well TEXT,
  sample_point TEXT,
  tag_point TEXT,
  fluid TEXT,
  issue_datetime TEXT, -- ISO 8601
  production_date TEXT, -- YYYY-MM-DD (data-base para consumo)
  test_start TEXT,
  test_end TEXT,
  production_period_start TEXT,
  production_period_end TEXT,
  avg_pressure_kPag REAL,
  avg_temperature_C REAL,
  point_pressure_kPag REAL,
  point_temperature_C REAL,
  source_file TEXT,
  page_count INTEGER,
  created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS lab_sample (
  sample_uid TEXT PRIMARY KEY,
  report_uid TEXT NOT NULL,
  sample_id TEXT,
  sample_type TEXT, -- CONSOLIDATED | INDIVIDUAL | SINGLE
  sampling_datetime TEXT,
  pressure_kPag REAL,
  temperature_C REAL,
  sampler_name TEXT,
  analyst_name TEXT,
  analyst_reg TEXT,
  page_no INTEGER,
  created_at TEXT DEFAULT (datetime('now')),
  FOREIGN KEY(report_uid) REFERENCES lab_report(report_uid)
);

CREATE TABLE IF NOT EXISTS lab_result (
  result_uid TEXT PRIMARY KEY,
  sample_uid TEXT NOT NULL,
  assay_name TEXT NOT NULL,
  result_value REAL,
  result_raw TEXT,
  uncert_value REAL,
  uncert_raw TEXT,
  unit TEXT,
  created_at TEXT DEFAULT (datetime('now')),
  FOREIGN KEY(sample_uid) REFERENCES lab_sample(sample_uid)
);

CREATE TABLE IF NOT EXISTS lab_equipment (
  equip_uid TEXT PRIMARY KEY,
  sample_uid TEXT NOT NULL,
  equipment TEXT,
  brand TEXT,
  model TEXT,
  serial TEXT,
  next_calibration_date TEXT,
  next_calibration_raw TEXT,
  created_at TEXT DEFAULT (datetime('now')),
  FOREIGN KEY(sample_uid) REFERENCES lab_sample(sample_uid)
);

CREATE TABLE IF NOT EXISTS lab_procedure (
  proc_uid TEXT PRIMARY KEY,
  report_uid TEXT NOT NULL,
  sample_uid TEXT,
  procedure_code TEXT,
  procedure_title TEXT,
  created_at TEXT DEFAULT (datetime('now')),
  FOREIGN KEY(report_uid) REFERENCES lab_report(report_uid),
  FOREIGN KEY(sample_uid) REFERENCES lab_sample(sample_uid)
);

CREATE TABLE IF NOT EXISTS lab_note (
  note_uid TEXT PRIMARY KEY,
  report_uid TEXT NOT NULL,
  sample_uid TEXT,
  note_type TEXT,
  note_text TEXT,
  created_at TEXT DEFAULT (datetime('now')),
  FOREIGN KEY(report_uid) REFERENCES lab_report(report_uid),
  FOREIGN KEY(sample_uid) REFERENCES lab_sample(sample_uid)
);

CREATE INDEX IF NOT EXISTS idx_lab_report_production_date ON lab_report(production_date);
CREATE INDEX IF NOT EXISTS idx_lab_sample_report_uid ON lab_sample(report_uid);
CREATE INDEX IF NOT EXISTS idx_lab_result_sample_uid ON lab_result(sample_uid);
CREATE INDEX IF NOT EXISTS idx_lab_equipment_sample_uid ON lab_equipment(sample_uid);
