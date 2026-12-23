# Ecommerce order warehouse

**What happens when a shipping update arrives after delivery?** In this replay, applying unique events in arrival order would understate delivered order value by **₹4,875,799 (23.8%)**. The warehouse keeps the highest version for each order and retains older updates in history. The result matches all 2,000 orders in the source snapshot.

[**Read the three-page report**](output/pdf/order-audit.pdf) · [Run locally](#run-locally) · [SQL merge](sql/merge.sql) · [Data model](docs/architecture.md) · [Tests](tests) · [GitHub Actions](https://github.com/mrravi07/ecommerce-pipeline/actions/workflows/pipeline.yml)

[![Streamlit dashboard showing delivered value by city and the delayed shipping update for order 27](screenshots/audit.png)](output/pdf/order-audit.pdf)

> **Synthetic case study** · 21 December 2026 cutoff · Seven cities · INR
>
> The [original CSV](raw_data/orders.csv) contains one row per order. The [generator](data_generator/events.py) constructs a controlled sequence of status changes, retries and errors. The comparison measures the effect of event ordering in that simulation.

## Follow order 27

A Mumbai order worth **₹191,904** arrives as Placed in file 01. File 03 records delivery at version 3. File 04 brings the missing shipping update at version 2. The [transaction](processing/warehouse.py) stores all three versions. The [merge](sql/merge.sql) leaves version 3 in the current table.

Across [67 orders](reports/late_orders.csv), choosing the last unique message would show ₹15,580,742 delivered. Choosing the highest version gives **₹20,456,541**. A [separate Python calculation](tests/test_pipeline.py) reads the physical files and checks both totals against the [SQL comparison](sql/arrival.sql).

[![Four stages from CSV ingestion to Parquet publication and the arrival sequence for order 27](screenshots/fulfilment-2.png)](docs/architecture.md)

## How the pipeline accounts for each message

| Stage | Count | Evidence |
|---|---:|---|
| Received | 3,078 | [Four input batches](reports/batches.csv) |
| Duplicate messages | 40 | Repeated deliveries with identical order ID, version and status |
| Invalid messages | 12 | [Four unknown orders, four invalid versions and four unsupported statuses](reports/rejects.csv) |
| Accepted versions | **3,026** | [History](reports/history.csv) retains 67 late versions that leave the current status unchanged |
| Current orders | **2,000** | [One fact per order](reports/orders.csv) |

**Replay and failure recovery.** A file digest prevents double loading. A conflicting status rolls back the entire batch, including its rejects and audit entry. The second run skipped all four files and reproduced the same seven CSVs.

**Publication checks.** Five [SQL checks](sql/checks.sql) returned [zero discrepancies](reports/checks.csv), including all 251 [date and city groups](reports/daily_city.csv). [PyArrow](processing/publish.py) independently read the four Parquet partitions and matched every order ID, group and amount against the source before the dashboard switched to the new release.

## What qualifies as delivered?

The source assigns order value to every row, including 256 future orders already marked Delivered. The warehouse recomputes price times quantity, gives scheduled orders priority and counts delivered value only for unscheduled deliveries. This metric describes fulfilment. The extract contains no payment or settlement records.

[![Order value split by scheduled, open, cancelled and delivered groups, with reconciliation results](screenshots/fulfilment-3.png)](sql/schema.sql)

## Run locally

Use Python 3.13. Create an environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Linux or macOS.

```bash
python -m pip install -r requirements.txt
python pipeline.py
python pipeline.py
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

The first run creates a DuckDB warehouse under `runtime/`. On the second run, expect `Committed 0 | skipped 4`. The dashboard also works from the checked-in reports before a local build.

- **Late updates** lets you trace any affected order through the files, compare totals by city and category, search/filter affected orders, and toggle **Midnight Dark** mode.
- **Order value** lets you filter by city, category, fulfilment group, and product search. Delhi has 43 delivered orders worth ₹3,299,038.
- **Daily trends** plots daily gross vs. delivered revenue with the 21 December cutoff, 7-day rolling average, and a city-by-date heatmap.
- **City & Products** adds an interactive City → Category Sunburst, Top Products leaderboard, City Performance Matrix, and a What-If late-event simulator.
- **Pipeline quality** shows the end-to-end Sankey message flow, batch ledger, SQL/PyArrow reconciliation checks, and quarantined rows by reason.

[Operations and recovery](docs/operations.md) · [Schema and scope](docs/architecture.md) · [City comparison](screenshots/fulfilment-1.png) · [Earlier dashboard](docs/operations.md#earlier-analytics-dashboard)

The project runs on one machine with one writer. Loading is incremental. Reconciliation and publication scan the full snapshot. GitHub Actions runs the 14 tests, rebuilds and replays the data, and publishes the PDF and Parquet files as workflow artifacts.

---

**Ravi Kumar Singh** · [Portfolio](https://mrravi07.vercel.app) · [LinkedIn](https://www.linkedin.com/in/ravi-kumar-singh-99777a2a6) · [GitHub](https://github.com/mrravi07)
