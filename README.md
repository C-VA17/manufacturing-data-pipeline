# Manufacturing Data Pipeline

**Turning messy daily factory files into clean tables that a dashboard can trust.**

![Production dashboard](images/dashboard.svg)

## Results
| Rows read | Loaded | Duplicates skipped | Rejected with a reason |
|---|---|---|---|
| 7,112 | 6,904 | 110 | 98 |

- Every row is accounted for. Rejected rows are kept with the file name, row number and reason.
- Running it twice does not create duplicates, and a failed file does not leave half its data behind.
- Data is stored as a star schema: one fact table and three dimension tables.
- `dashboard.py` makes an interactive Plotly page and exports the tables as CSV files, ready to load into Power BI.

**What it means:** a dashboard is only as good as the checks before it.

## Skills shown
Python, SQL, ETL, data quality checks, star schema design, Plotly, automated tests

## Run it
```bash
pip install -r requirements.txt
python make_raw.py
python pipeline.py
python dashboard.py
python -m pytest
```

## Limits
- The input files are simulated.
- SQLite suits a small demo. A real factory would use a server or cloud database and a scheduler.

*Built with AI assistance (Claude).*
