"""Transactional loading of a fixed order catalogue and incremental status files."""
import csv
import hashlib
import io
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from data_generator.events import FIELDS

SQL = Path(__file__).resolve().parents[1] / "sql"
STATUSES = {"Placed", "Shipped", "Delivered", "Cancelled"}


def sql(name):
    return (SQL / f"{name}.sql").read_text(encoding="utf-8")


@contextmanager
def transaction(db):
    db.execute("BEGIN")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def read_file(path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest(), io.StringIO(data.decode("utf-8-sig"))


def initialize(db, snapshot, cutoff):
    digest, stream = read_file(snapshot)
    with transaction(db):
        db.execute(sql("schema"))
        previous = db.execute("SELECT * FROM source_snapshot").fetchall()
        if previous:
            if previous != [(digest, cutoff)]:
                raise ValueError("Snapshot or cutoff changed. Use a new runtime directory.")
            return
        rows = []
        for item in csv.DictReader(stream, strict=True):
            if None in item or item["is_scheduled"] not in {"True", "False"}:
                raise ValueError("Malformed snapshot record")
            day = datetime.fromisoformat(item["timestamp"]).date()
            scheduled = item["is_scheduled"] == "True"
            if scheduled != (day > cutoff):
                raise ValueError(f"Scheduling flag disagrees with cutoff for {item['order_id']}")
            labels = [item[k].strip() for k in ("product", "category", "city")]
            if not all(labels):
                raise ValueError("Missing product, category or city")
            rows.append((int(item["order_id"]), int(item["customer_id"]), *labels,
                         day, scheduled, item["status"], int(item["price"]), int(item["quantity"])))
        if not rows:
            raise ValueError("Empty order snapshot")
        db.executemany("INSERT INTO order_details VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        db.execute("INSERT INTO source_snapshot VALUES (?,?)", [digest, cutoff])


def unsigned(value):
    return value.isascii() and value.isdigit() and len(value) <= 19


def parse_events(stream, batch, known):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != FIELDS:
        raise ValueError("Unexpected event header")
    events, rejects = {}, []
    received = 0
    for received, row in enumerate(reader, start=1):
        if len(row) != 3:
            raise ValueError(f"Malformed record {received} in {batch}")
        raw_id, raw_version, status = row
        if not unsigned(raw_id) or int(raw_id) not in known:
            reason = "Unknown order"
        elif not unsigned(raw_version) or not 0 < int(raw_version) < 2**63:
            reason = "Invalid version"
        elif status not in STATUSES:
            reason = "Unsupported status"
        else:
            key = (int(raw_id), int(raw_version))
            if events.setdefault(key, status) != status:
                raise ValueError(f"Conflicting version {key} within {batch}")
            continue
        rejects.append((batch, received, *row, reason))
    if not received:
        raise ValueError("Empty event file")
    return received, rejects, [(k, v, s, batch) for (k, v), s in events.items()]


def load_batch(db, path):
    """Return False on an exact replay. One transaction includes the audit trail."""
    digest, stream = read_file(path)
    batch = path.name
    with transaction(db):
        previous = db.execute("SELECT digest FROM batches WHERE batch = ?", [batch]).fetchone()
        if previous:
            if previous[0] != digest:
                raise ValueError(f"Changed contents for committed file {batch}")
            return False
        known = {r[0] for r in db.execute("SELECT order_id FROM order_details").fetchall()}
        received, rejects, rows = parse_events(stream, batch, known)
        if rejects:
            db.executemany("INSERT INTO rejects VALUES (?,?,?,?,?,?)", rejects)
        db.execute("CREATE OR REPLACE TEMP TABLE stage AS FROM events LIMIT 0")
        if rows:
            db.executemany("INSERT INTO stage VALUES (?,?,?,?)", rows)
        conflict = db.execute("""
            SELECT s.order_id, s.version FROM stage s JOIN events e USING (order_id, version)
            WHERE s.status <> e.status LIMIT 1
        """).fetchone()
        if conflict:
            raise ValueError(f"Conflicting version {conflict} in {batch}")
        db.execute("""
            CREATE OR REPLACE TEMP TABLE incoming AS
            SELECT s.* FROM stage s ANTI JOIN events e USING (order_id, version)
        """)
        db.execute(sql("merge"))
        accepted, changed = db.execute("""
            SELECT (SELECT count(*) FROM incoming), (SELECT count(*) FROM winners)
        """).fetchone()
        duplicates = received - accepted - len(rejects)
        db.execute("INSERT INTO batches VALUES (?,?,?,?,?,?,?,?)",
                   [batch, digest, received, accepted, duplicates, len(rejects),
                    accepted - changed, changed])
    return True
