"""Extract, check, clean and load daily CSV files into a SQLite star schema."""
import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd

LINES, PRODUCTS = {"L1", "L2", "L3"}, {"AP-100", "AP-200"}
SCHEMA = Path(__file__).parent / "sql" / "schema.sql"


def clean(raw):
    """Return (good rows, rejected rows with a reason). No row is dropped silently."""
    d = raw.apply(lambda s: s.str.strip())
    d["line"], d["result"] = d.line.str.upper(), d.result.str.upper()
    d["ts"] = pd.to_datetime(d.timestamp, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    d["cycle"] = pd.to_numeric(d.cycle_time_s, errors="coerce")
    checks = [("missing serial", d.serial.eq("")), ("bad timestamp", d.ts.isna()), ("unknown line", ~d.line.isin(LINES)),
              ("unknown product", ~d["product"].isin(PRODUCTS)), ("bad cycle time", ~d.cycle.between(1, 600)), ("bad result", ~d.result.isin({"PASS", "FAIL"}))]
    reason = pd.Series("", index=d.index)
    for name, bad in checks: reason = reason.mask(bad & reason.eq(""), name)
    return d[reason.eq("")], raw[reason.ne("")].assign(reason=reason[reason.ne("")])


def dim_ids(con, table, col, values):
    con.executemany(f"INSERT OR IGNORE INTO {table} ({col}) VALUES (?)", [(v,) for v in sorted(set(values))])
    return {v: i for i, v in con.execute(f"SELECT {table[4:]}_id, {col} FROM {table}")}


def load_file(con, path):
    """Load one file in a single transaction. Files already loaded are skipped."""
    path = Path(path)
    if con.execute("SELECT 1 FROM load_log WHERE source_file = ?", (path.name,)).fetchone(): return None
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    good, bad = clean(raw)
    with con:
        lines, products = dim_ids(con, "dim_line", "line", good.line), dim_ids(con, "dim_product", "product", good["product"])
        con.executemany("INSERT OR IGNORE INTO dim_date VALUES (?, ?, ?)", {(int(f"{t:%Y%m%d}"), f"{t:%Y-%m-%d}", f"{t:%A}") for t in good.ts})
        start = con.execute("SELECT COUNT(*) FROM fact_unit").fetchone()[0]
        con.executemany("INSERT OR IGNORE INTO fact_unit VALUES (?, ?, ?, ?, ?, ?, ?)",
                        [(r.serial, int(f"{r.ts:%Y%m%d}"), lines[r.line], products[r.product], str(r.ts), r.cycle, int(r.result == "PASS")) for r in good.itertuples()])
        loaded = con.execute("SELECT COUNT(*) FROM fact_unit").fetchone()[0] - start
        con.executemany("INSERT INTO rejected_row VALUES (?, ?, ?, ?)", [(path.name, int(i) + 2, r.pop("reason"), json.dumps(r)) for i, r in zip(bad.index, bad.to_dict("records"))])
        con.execute("INSERT INTO load_log VALUES (?, ?, ?, ?, ?)", (path.name, len(raw), loaded, len(good) - loaded, len(bad)))
    return loaded


def run(raw="raw", db="warehouse.db"):
    con = sqlite3.connect(db); con.execute("PRAGMA foreign_keys = ON"); con.executescript(SCHEMA.read_text())
    results = [load_file(con, p) for p in sorted(Path(raw).glob("*.csv"))]
    print(f"Files loaded: {sum(r is not None for r in results)}, skipped (already loaded): {sum(r is None for r in results)}")
    return con


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__); a.add_argument("--raw", default="raw"); a.add_argument("--db", default="warehouse.db")
    o = a.parse_args(); con = run(o.raw, o.db)
    print(pd.read_sql("SELECT SUM(rows_read) AS rows_read, SUM(rows_loaded) AS loaded, SUM(duplicates) AS duplicates, SUM(rejected) AS rejected FROM load_log", con).to_string(index=False))
    print(pd.read_sql("SELECT reason, COUNT(*) AS n FROM rejected_row GROUP BY reason ORDER BY n DESC", con).to_string(index=False))
