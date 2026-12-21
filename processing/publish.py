"""Gate publication on SQL checks and a separate read of partitioned Parquet."""
import csv
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from processing.warehouse import sql

EXPORTS = {
    "orders": """SELECT order_id, order_date, city, category, product, status,
                 version, bucket, gross_inr, delivered_inr FROM fact_orders ORDER BY order_id""",
    "daily_city": "FROM daily_city ORDER BY order_date, city",
    "batches": "FROM batches ORDER BY batch",
    "rejects": "FROM rejects ORDER BY batch, record_no",
    "checks": "FROM validations ORDER BY check_name",
    "history": "FROM events ORDER BY order_id, version",
    "late_orders": sql("arrival").strip().rstrip(";"),
}


def audit_parquet(snapshot, folder):
    # Compute directly from the source, independent of the SQL classification.
    expected = Counter()
    with snapshot.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            gross = int(r["price"]) * int(r["quantity"])
            if r["is_scheduled"] == "True":
                bucket = "Scheduled"
            else:
                bucket = {"Placed": "Open", "Shipped": "Open"}.get(r["status"], r["status"])
            expected[(int(r["order_id"]), bucket, gross, gross if bucket == "Delivered" else 0)] += 1
    table = pq.read_table(folder, columns=["order_id", "bucket", "gross_inr", "delivered_inr"])
    actual = Counter(zip(*(column.to_pylist() for column in table.columns)))
    if expected != actual:
        raise ValueError("Parquet does not reconcile with order IDs, buckets or values")


def publish(db, snapshot: Path, runtime: Path):
    db.execute("CREATE OR REPLACE TEMP TABLE validations AS " + sql("checks"))
    failures = db.execute("FROM validations WHERE mismatches <> 0").fetchall()
    if failures:
        raise ValueError(f"Reconciliation failed: {failures}")
    # Build and audit in isolation. Expose the release with one pointer replacement.
    with TemporaryDirectory(dir=runtime) as tmp:
        stage = Path(tmp) / "export"
        stage.mkdir()
        lake = stage / "parquet"
        db.execute("COPY fact_orders TO ? (FORMAT PARQUET, PARTITION_BY (bucket), COMPRESSION ZSTD)",
                   [str(lake)])
        audit_parquet(snapshot, lake)
        for name, query in EXPORTS.items():
            db.execute(f"COPY ({query}) TO ? (HEADER, FORMAT CSV)", [str(stage / f"{name}.csv")])
        # Preserve the previous release for any dashboard readers still using it.
        destination = runtime / ("release-" + Path(tmp).name)
        stage.rename(destination)
        pointer = Path(tmp) / "current.txt"
        pointer.write_text(destination.name, encoding="utf-8")
        pointer.replace(runtime / "current.txt")
    return destination
