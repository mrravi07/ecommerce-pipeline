"""Create a deterministic replay fixture from the original single-order snapshot."""
import csv
from pathlib import Path

FIELDS = ["order_id", "version", "status"]


def generate(snapshot: Path, directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    with snapshot.open(encoding="utf-8", newline="") as f:
        orders = list(csv.DictReader(f))
    initial, dispatch, completed, delayed = [], [], [], []
    for order in orders:
        key, status = int(order["order_id"]), order["status"]
        # The source gives no lifecycle for scheduled orders. Preserve their flags.
        if order["is_scheduled"] == "True":
            initial.append((key, 1, status))
            continue
        initial.append((key, 1, "Placed"))
        if status in ("Cancelled", "Shipped"):
            dispatch.append((key, 2, status))
        elif status == "Delivered":
            completed.append((key, 3, status))
            shipping = delayed if len(completed) % 4 == 0 else dispatch
            shipping.append((key, 2, "Shipped"))

    # Repeat 40 messages, then inject 4 instances of each contract violation.
    retries = completed[:40]
    invalid = []
    for i, (key, _, _) in enumerate(initial[:4]):
        invalid.extend([(-1 - i, 1, "Placed"), (key, 0, "Placed"), (key, 4, "Lost")])
    batches = {
        "01_open.csv": initial,
        "02_dispatch.csv": dispatch,
        "03_delivery.csv": completed,
        "04_backfill.csv": delayed + retries + invalid,
    }
    paths = []
    for name, rows in batches.items():
        path = directory / name
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)
        paths.append(path)
    return paths
