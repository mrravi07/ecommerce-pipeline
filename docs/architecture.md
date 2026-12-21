# Order warehouse design

The [source extract](../raw_data/orders.csv) is a synthetic snapshot from 21 December 2026. It has one product per order, whole-rupee unit prices and a single status per row. It contains neither a message log nor delivery timestamps. The replay is a controlled experiment that reconstructs the source state. It cannot estimate real shipping delays.

## From a snapshot to an event history

[events.py](../data_generator/events.py) constructs four UTF-8 CSVs with the header `order_id,version,status`. The warehouse ranks versions within each order. The fixture uses the numeric prefix in each filename to model arrival order.

| File | Rows | Contents |
|---|---:|---|
| 01_open | 2,000 | Start unscheduled orders as Placed. Keep scheduled rows at their source status. |
| 02_dispatch | 688 | Cancel 242 orders and ship 446 orders, all at version 2. |
| 03_delivery | 271 | Deliver orders at version 3. Every fourth one is still missing its shipping event. |
| 04_backfill | 119 | Send 67 delayed version 2 events, 40 repeated deliveries and 12 deliberately invalid messages. |

The [Python loader](../processing/warehouse.py) checks the file before merging. An identical filename and SHA-256 digest skips the file. A different digest under a committed name stops the run. The digest normalizes CRLF to LF for Windows and Linux compatibility.

The loader rejects unknown IDs, nonpositive or malformed versions, and unsupported statuses. Each reject retains the original fields and a one-based data record number. Missing headers, wrong field counts, empty files and conflicting statuses for one key fail the file. Duplicate keys with identical payloads count once, even across files.

## Tables and grain

| DuckDB object | One row represents | Purpose |
|---|---|---|
| `source_snapshot` | The original extract | Fixes the digest and reporting cutoff for the warehouse. |
| `order_details` | Order ID | Supplies product, city, date, unit price, quantity and reference status. |
| `batches` | Committed filename | Accounts for received, accepted, duplicate, rejected, stale and changed counts. |
| `rejects` | Filename and record number | Retains the row and validation reason. |
| `events` | Order ID and version | Keeps the first accepted copy, including out-of-order events. |
| `current_status` | Order ID | Holds the winning version and status. |
| `fact_orders` | Order ID with a status | Joins the details to the winner and derives fulfilment group and values. |
| `daily_city` | Order date and city | Aggregates orders, gross value, delivered orders and delivered value. |

The [merge](../sql/merge.sql) appends new versions to history and updates only affected IDs. It ranks incoming rows newer than the current version and selects one winner per key. A transaction covers the entire batch, including rejects and the ledger. An exception rolls that batch back. Previous files stay committed.

The [views](../sql/schema.sql) compute gross value from unit price times quantity. They ignore the input revenue column. The cutoff date must agree with the scheduling flag. Scheduled orders take precedence over every status. Deliveries use **order date** for grouping because delivery timestamps are unavailable. Delivered value excludes scheduled, open and cancelled orders. It does not measure cash collection, settlement or profit.

## Why file order fails

The [comparison query](../sql/arrival.sql) uses the last unique version to arrive in the four named batches. Each file has at most one distinct valid version per ID in this fixture. The experiment holds deduplication constant and changes only how the current status is selected.

| Method | Delivered value |
|---|---:|
| Apply valid messages in file order, including repeats | ₹16,390,596 |
| Deduplicate, then apply in file order | ₹15,580,742 |
| Deduplicate, then keep the highest version | ₹20,456,541 |

Ten repeated deliveries follow a stale shipment in the last file. They happen to restore ₹809,854 when retries are applied. The [independent test](../tests/test_pipeline.py) processes the physical input files in Python to verify all three results.

## Publication boundary

Five [SQL checks](../sql/checks.sql) compare the winner with history, current status with the snapshot, delivered amounts with the business rule, daily groups with the source and ledger counts with stored records. They run after all four files because the earlier state is intentionally incomplete.

The [publisher](../processing/publish.py) writes Zstandard-compressed Parquet, partitioned by fulfilment group. PyArrow reads it back and compares the multiset of order ID, group, gross value and delivered value against the CSV. A successful run exposes seven CSVs and the Parquet dataset by replacing a small pointer file. A failed audit leaves the previous pointer in place.

## Limits

This design uses one local writer. The Python validator keeps the catalogue and one batch in memory. The merge is incremental, while the checks and exports scan the full snapshot. Larger deployments would need bounded staging, a partition refresh strategy and retention rules. Version numbers must come from a trusted source in a real pipeline.
