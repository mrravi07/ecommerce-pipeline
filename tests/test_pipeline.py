import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import duckdb

from data_generator.events import generate
from pipeline import CUTOFF, ROOT, SNAPSHOT, run
from processing.publish import EXPORTS, audit_parquet, publish
from processing.warehouse import initialize, load_batch, sql


class BatchTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.source = self.root / "orders.csv"
        lines = SNAPSHOT.read_text(encoding="utf-8").splitlines()
        self.source.write_text("\n".join(lines[:3]), encoding="utf-8")
        initialize(self.db, self.source, CUTOFF)

    def load(self, body, name="demo.csv"):
        path = self.root / name
        path.write_text("order_id,version,status\n" + body, encoding="utf-8")
        return load_batch(self.db, path)

    def rows(self, query):
        return self.db.execute(query).fetchall()

    def test_replay_and_changed_file(self):
        self.assertTrue(self.load("1,1,Placed"))
        self.assertFalse(self.load("1,1,Placed"))
        with self.assertRaisesRegex(ValueError, "Changed contents"):
            self.load("1,2,Shipped")
        self.assertEqual(self.rows("FROM current_status"), [(1, 1, "Placed")])

    def test_duplicate_within_and_across_files(self):
        self.load("1,1,Placed\n1,1,Placed")
        self.load("1,1,Placed", "again.csv")
        self.assertEqual(self.rows("SELECT sum(accepted),sum(duplicates) FROM batches"), [(1, 2)])

    def test_older_event_and_multiple_versions(self):
        self.load("1,3,Delivered\n1,1,Placed")
        self.load("1,2,Shipped", "late.csv")
        self.assertEqual(self.rows("SELECT count(*) FROM events"), [(3,)])
        self.assertEqual(self.rows("SELECT version, delivered_inr FROM fact_orders"), [(3, 3870)])

    def test_scheduled_has_priority_over_status(self):
        self.load("2,1,Delivered")
        self.assertEqual(self.rows("SELECT bucket, delivered_inr FROM fact_orders"), [("Scheduled", 0)])

    def test_entirely_invalid_batch(self):
        self.load("na,1,Placed\n1,-1,Delivered\n1,1,Lost\n2,1.2,Placed")
        self.assertEqual(self.rows("SELECT received, accepted, rejected FROM batches"), [(4, 0, 4)])
        self.assertEqual(self.rows("SELECT count(DISTINCT reason) FROM rejects"), [(3,)])

    def test_conflict_rolls_back_quarantine(self):
        self.load("1,1,Placed")
        with self.assertRaisesRegex(ValueError, "Conflicting version"):
            self.load("1,0,Placed\n1,1,Shipped\n2,1,Placed", "second.csv")
        for table, n in (("batches", 1), ("rejects", 0), ("events", 1), ("current_status", 1)):
            self.assertEqual(self.rows(f"SELECT count(*) FROM {table}"), [(n,)])

    def test_conflicting_versions_in_one_file(self):
        with self.assertRaisesRegex(ValueError, "Conflicting version"):
            self.load("1,1,Placed\n1,1,Delivered")
        self.assertEqual(self.rows("FROM events"), [])

    def test_failure_after_merge_is_atomic(self):
        with patch("processing.warehouse.sql", return_value=sql("merge") + " SELECT * FROM missing;"):
            with self.assertRaises(duckdb.Error):
                self.load("1,1,Placed\n1,0,Shipped")
        for table in ("batches", "rejects", "events", "current_status"):
            self.assertEqual(self.rows(f"FROM {table}"), [])
        self.assertTrue(self.load("1,1,Placed"))

    def test_changed_snapshot_requires_separate_warehouse(self):
        with self.assertRaisesRegex(ValueError, "Snapshot or cutoff changed"):
            initialize(self.db, SNAPSHOT, CUTOFF)

    def test_structural_errors_fail_closed(self):
        for body in ("", "1,1,Placed,extra", "1,1"):
            with self.assertRaises(ValueError):
                self.load(body)
        self.assertEqual(self.rows("FROM batches"), [])

    def test_bad_publication_preserves_last_good_release(self):
        for path in generate(self.source, self.root / "input"):
            load_batch(self.db, path)
        release = publish(self.db, self.source, self.root)
        with self.assertRaisesRegex(ValueError, "Parquet"):
            audit_parquet(SNAPSHOT, release / "parquet")
        self.db.execute("UPDATE current_status SET status='Cancelled' WHERE order_id=1")
        with self.assertRaisesRegex(ValueError, "Reconciliation failed"):
            publish(self.db, self.source, self.root)
        self.assertEqual((self.root / "current.txt").read_text(), release.name)


class DemoTest(unittest.TestCase):
    def test_clean_build_replay_and_snapshot_parity(self):
        with TemporaryDirectory() as temp:
            runtime = Path(temp)
            first, initial = run(runtime)
            second, replay = run(runtime)
            self.assertEqual((first, second), (4, 0))
            for name in EXPORTS:
                def read(folder):
                    return (folder / f"{name}.csv").read_text(encoding="utf-8")
                self.assertEqual(read(initial), read(replay), name)
                self.assertEqual(read(initial), read(ROOT / "reports"), name)

            # Keep the first copy of each version, then apply unique events in file order.
            with SNAPSHOT.open(encoding="utf-8") as f:
                orders = {r["order_id"]: r for r in csv.DictReader(f)}
            last = {}
            seen = set()
            raw_last = {}
            for file in sorted((runtime / "incoming").glob("*.csv")):
                with file.open(encoding="utf-8") as f:
                    for r in csv.DictReader(f):
                        if (r["order_id"] in orders and int(r["version"]) > 0
                                and r["status"] in {"Placed", "Shipped", "Delivered", "Cancelled"}):
                            raw_last[r["order_id"]] = r["status"]
                            key = (r["order_id"], r["version"])
                            if key not in seen:
                                last[r["order_id"]] = r["status"]
                                seen.add(key)
            def total(statuses):
                return sum(int(r["price"]) * int(r["quantity"]) for k, r in orders.items()
                           if r["is_scheduled"] == "False" and statuses[k] == "Delivered")
            correct = total({k: r["status"] for k, r in orders.items()})
            self.assertEqual((correct, total(last)), (20456541, 15580742))
            self.assertEqual(total(raw_last), 16390596)
            with (replay / "late_orders.csv").open(encoding="utf-8") as f:
                late = list(csv.DictReader(f))
            self.assertEqual(len(late), 67)
            self.assertEqual(sum(int(r["difference_inr"]) for r in late), correct - total(last))
