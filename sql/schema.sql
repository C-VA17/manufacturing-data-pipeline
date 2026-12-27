CREATE TABLE IF NOT EXISTS dim_line    (line_id INTEGER PRIMARY KEY, line TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS dim_product (product_id INTEGER PRIMARY KEY, product TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS dim_date    (date_id INTEGER PRIMARY KEY, date TEXT UNIQUE NOT NULL, weekday TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fact_unit (
    serial TEXT PRIMARY KEY,                       -- one row per unit, so reloading cannot duplicate
    date_id INTEGER NOT NULL REFERENCES dim_date, line_id INTEGER NOT NULL REFERENCES dim_line,
    product_id INTEGER NOT NULL REFERENCES dim_product,
    finished_at TEXT NOT NULL, cycle_time_s REAL NOT NULL CHECK (cycle_time_s > 0), passed INTEGER NOT NULL CHECK (passed IN (0, 1)));
CREATE TABLE IF NOT EXISTS rejected_row (source_file TEXT, row_number INTEGER, reason TEXT, raw TEXT, PRIMARY KEY (source_file, row_number));
CREATE TABLE IF NOT EXISTS load_log (source_file TEXT PRIMARY KEY, rows_read INTEGER, rows_loaded INTEGER, duplicates INTEGER, rejected INTEGER);
CREATE VIEW IF NOT EXISTS v_daily AS
SELECT d.date, l.line, p.product, COUNT(*) AS units, ROUND(100.0 * AVG(f.passed), 2) AS yield_pct, ROUND(AVG(f.cycle_time_s), 2) AS avg_cycle_s
FROM fact_unit f JOIN dim_date d USING (date_id) JOIN dim_line l USING (line_id) JOIN dim_product p USING (product_id)
GROUP BY d.date, l.line, p.product;
