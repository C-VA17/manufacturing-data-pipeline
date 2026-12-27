"""Write messy daily CSV files, like exports from different shop-floor systems."""
from pathlib import Path

import numpy as np
import pandas as pd


def make_raw(folder="raw", days=14, per_day=500, seed=9):
    rng, folder = np.random.default_rng(seed), Path(folder)
    folder.mkdir(exist_ok=True)
    for f in folder.glob("*.csv"): f.unlink()
    for k in range(days):
        day = pd.Timestamp("2026-03-02") + pd.Timedelta(days=k)
        d = pd.DataFrame({"serial": [f"SN{k:02d}{i:05d}" for i in range(per_day)],
                          "timestamp": (day + pd.to_timedelta(np.sort(rng.integers(6 * 3600, 22 * 3600, per_day)), unit="s")).strftime("%Y-%m-%d %H:%M:%S"),
                          "line": rng.choice(["L1", "L2", "L3"], per_day), "product": rng.choice(["AP-100", "AP-200"], per_day, p=[.6, .4]),
                          "cycle_time_s": rng.normal(61, 4, per_day).round(1), "result": np.where(rng.random(per_day) < .965, "PASS", "FAIL")})
        d["line"] = np.where(rng.random(per_day) < .1, d.line.str.lower() + " ", d.line)              # untidy text
        d["result"] = np.where(rng.random(per_day) < .1, d.result.str.title(), d.result)
        d["cycle_time_s"] = d.cycle_time_s.astype(object)
        for col, bad, rate in (("cycle_time_s", "ERR", .006), ("cycle_time_s", -1, .004), ("line", "L9", .003), ("serial", "", .003), ("timestamp", "n/a", .002)):
            d.loc[rng.random(per_day) < rate, col] = bad
        d = pd.concat([d, d.sample(8, random_state=k)])                                               # repeated rows
        d.to_csv(folder / f"line_export_{day:%Y%m%d}.csv", index=False)


if __name__ == "__main__": make_raw(); print("Created raw/")
