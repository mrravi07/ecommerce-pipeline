# Running and recovering the demo

Use Python 3.13 from the repository root. Install the [pinned dependencies](../requirements.txt) in an isolated environment. There are no API keys or external services.

```bash
python -m pip install -r requirements.txt
python pipeline.py
python pipeline.py
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

The first run in a new directory prints `Committed 4 | skipped 0`. The second prints `Committed 0 | skipped 4`. Both validate and export the results. The dashboard uses the release named in `runtime/current.txt` or the committed sample under `reports/` when that pointer is absent.

## Inspect the warehouse

Run this in a Python session from the repository root after the pipeline exits.

```python
from pathlib import Path
import duckdb

with duckdb.connect("runtime/orders.duckdb", read_only=True) as db:
    print(db.sql("SELECT * FROM events WHERE order_id = 27 ORDER BY batch").fetchall())
    print(db.sql("SELECT bucket, count(*), sum(delivered_inr) FROM fact_orders GROUP BY 1").fetchall())
    print(db.sql(Path("sql/checks.sql").read_text()).fetchall())

release = Path("runtime") / Path("runtime/current.txt").read_text()
files = str(release / "parquet" / "*" / "*.parquet")
print(duckdb.read_parquet(files, hive_partitioning=True).aggregate("bucket, count(*)").fetchall())
```

## Recovery

| Symptom | Action |
|---|---|
| A file or cutoff changed | Check the snapshot and generator against Git. Use `python pipeline.py --runtime tmp/rebuild` to build a separate warehouse while keeping the last good release. |
| An event has two statuses for one version | Identify the conflicting order and version from the exception. Resolve it at the producer and rerun with the canonical input. |
| A batch fails during the merge | Correct the cause and rerun the same command. The failed file has no committed ledger entry. |
| A reconciliation check fails | Run the SQL above and inspect the affected order, history and source. Rebuild in a separate directory if the local state was edited. |
| A release fails during export | Fix the storage or data issue and rerun. The prior release stays available to dashboard readers. |

The demo recreates its four files under `runtime/incoming` on every invocation. Keep external data outside that directory. A custom runtime does not change the dashboard's default pointer. Each successful export gets a new release directory. Retain the current and any in-use releases when cleaning up old outputs.

## Verification and report

The [workflow](../.github/workflows/pipeline.yml) runs on pushes, pull requests, manual dispatch and a daily schedule. Its token has read-only repository access. It validates a fresh build and replay, runs dashboard tests and uploads the PDF and latest Parquet dataset for seven days.

The [report renderer](../reports/render.py) reads the versioned sample CSVs. The integration test compares each of them with the fresh export. To regenerate the report and its page previews, run the following with Poppler on the path.

```bash
python reports/render.py
pdftoppm -scale-to 1500 -png output/pdf/order-audit.pdf screenshots/fulfilment
```

## Earlier analytics dashboard

The original [dashboard](../legacy/app.py), [screenshots](../legacy/screenshots) and CSV scripts remain available. To open the archived dashboard locally, install `python -m pip install -r legacy/requirements.txt` and run `python -m streamlit run legacy/app.py`. Its demo login is unsuitable for deployment. The archived scripts generate data under `runtime/legacy` and feed the older `processed_data` export. They are separate from the warehouse and CI.
