"""Rebuild the demo from a fixed order snapshot or replay it safely."""
import argparse
from datetime import date
from pathlib import Path

import duckdb

from data_generator.events import generate
from processing.publish import publish
from processing.warehouse import initialize, load_batch

ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "raw_data/orders.csv"
CUTOFF = date(2026, 12, 21)


def run(runtime=ROOT / "runtime"):
    runtime.mkdir(exist_ok=True, parents=True)
    with duckdb.connect(str(runtime / "orders.duckdb")) as db:
        initialize(db, SNAPSHOT, CUTOFF)
        paths = generate(SNAPSHOT, runtime / "incoming")
        committed = sum(load_batch(db, path) for path in paths)
        print(f"Committed {committed} | skipped {len(paths) - committed}")
        release = publish(db, SNAPSHOT, runtime)
        print(db.execute("SELECT bucket, count(*) AS orders, sum(gross_inr) AS value_inr "
                         "FROM fact_orders GROUP BY bucket ORDER BY bucket").fetchdf().to_string(index=False))
        print(f"SQL and Parquet checks passed | {release}")
        return committed, release


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, default=ROOT / "runtime")
    run(parser.parse_args().runtime)
