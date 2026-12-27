import pandas as pd

from make_raw import make_raw
from pipeline import clean, run

GOOD = dict(serial="A1", timestamp="2026-03-02 08:00:00", line=" l1", product="AP-100", cycle_time_s="60", result="Pass")


def test_tidy_text_is_fixed_and_bad_rows_are_explained():
    rows = [GOOD, {**GOOD, "serial": ""}, {**GOOD, "cycle_time_s": "ERR"}, {**GOOD, "line": "L9"}]
    good, bad = clean(pd.DataFrame(rows))
    assert good.line.tolist() == ["L1"] and good.result.tolist() == ["PASS"]
    assert bad.reason.tolist() == ["missing serial", "bad cycle time", "unknown line"]


def test_every_row_is_accounted_for_and_reruns_change_nothing(tmp_path):
    make_raw(tmp_path / "raw", days=3); db = tmp_path / "w.db"
    con = run(tmp_path / "raw", db)
    read, *parts = con.execute("SELECT SUM(rows_read), SUM(rows_loaded), SUM(duplicates), SUM(rejected) FROM load_log").fetchone()
    before = con.execute("SELECT COUNT(*) FROM fact_unit").fetchone()
    assert read == sum(parts) == 3 * 508
    assert run(tmp_path / "raw", db).execute("SELECT COUNT(*) FROM fact_unit").fetchone() == before
