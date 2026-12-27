"""Build an interactive Plotly page and export the tables for Power BI."""
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

con = sqlite3.connect("warehouse.db")
Path("powerbi").mkdir(exist_ok=True)
for t in ("fact_unit", "dim_date", "dim_line", "dim_product"): pd.read_sql(f"SELECT * FROM {t}", con).to_csv(f"powerbi/{t}.csv", index=False)
d = pd.read_sql("""SELECT date, line, SUM(units) AS units, SUM(units * yield_pct) / SUM(units) AS yield_pct FROM v_daily GROUP BY date, line""", con)
r = pd.read_sql("SELECT reason, COUNT(*) AS n FROM rejected_row GROUP BY reason ORDER BY n", con)
total, y = pd.read_sql("SELECT COUNT(*) AS n, 100 * AVG(passed) AS y FROM fact_unit", con).iloc[0]
fig = make_subplots(2, 2, specs=[[{"colspan": 2}, None], [{}, {}]], subplot_titles=("Daily yield by line (%)", "Units per day", "Rows rejected by reason"), vertical_spacing=.16)
for (line, g), c in zip(d.groupby("line"), ("#2a5d84", "#e0a030", "#5b8c5a")):
    fig.add_scatter(x=g.date, y=g.yield_pct.round(2), name=line, line_color=c, legendgroup=line, row=1, col=1)
    fig.add_bar(x=g.date, y=g.units, name=line, marker_color=c, legendgroup=line, showlegend=False, row=2, col=1)
fig.add_bar(x=r.n, y=r.reason, orientation="h", marker_color="#c8432b", showlegend=False, row=2, col=2)
fig.update_layout(barmode="stack", template="plotly_white", height=720, title=f"Production overview: {int(total):,} units, {y:.2f}% yield")
fig.write_html("dashboard.html", include_plotlyjs="cdn"); print(f"{int(total)} units, yield {y:.2f}%: wrote dashboard.html and powerbi/")
