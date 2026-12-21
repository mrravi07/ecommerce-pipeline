"""Build the case study from the verified CSVs beside this script."""
import csv
from collections import Counter
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/pdf"
OUT.mkdir(exist_ok=True, parents=True)


def read(name):
    with (HERE / f"{name}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


orders, late, batches = read("orders"), read("late_orders"), read("batches")
checks, daily = read("checks"), read("daily_city")
assert len(checks) == 5 and all(int(r["mismatches"]) == 0 for r in checks)
actual, missed, counts, values = Counter(), Counter(), Counter(), Counter()
for r in orders:
    actual[r["city"]] += int(r["delivered_inr"])
    counts[r["bucket"]] += 1
    values[r["bucket"]] += int(r["gross_inr"])
for r in late:
    missed[r["city"]] += int(r["difference_inr"])
total, gap = sum(actual.values()), sum(missed.values())
assert (len(orders), len(late), total, gap) == (2000, 67, 20456541, 4875799)
example = next(r for r in late if r["order_id"] == "27")
assert example["difference_inr"] == "191904"
assert len(daily) == 251 and sum(int(r["delivered_inr"]) for r in daily) == total

W, H = 1200, 720
c = Canvas(str(OUT / "order-audit.pdf"), pagesize=(W, H), invariant=True)
c.setTitle("Order fulfilment | Late events and warehouse reconciliation")
c.setAuthor("Ravi Kumar Singh")
navy, blue, sky, slate = "#112644", "#3456B6", "#D6E3FF", "#475E78"
paper, pale, line, white = "#FFFFFF", "#F0F4FC", "#D5DEEC", "#FFFFFF"
amber, mint, green = "#FFB15F", "#86E4CE", "#006552"


def box(x, y, w, h, color, radius=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x, H-y-h, w, h, radius, stroke=0, fill=1)


def label(x, y, value, size=16, color=navy, bold=False, right=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.setFillColor(HexColor(color))
    (c.drawRightString if right else c.drawString)(x, H-y, str(value))


def header(page, section, title, deck):
    box(0, 0, W, H, paper)
    box(50, 35, 14, 14, blue, 3)
    label(74, 47, "ORDER FULFILMENT    /    " + section, 14, blue, True)
    label(1150, 47, "21 DEC 2026     /     SYNTHETIC DATA", 13, slate, True, True)
    label(50, 106, title, 39, navy, True)
    label(50, 143, deck, 19, slate)
    box(50, 658, 1100, 1, line)
    label(50, 688, "Ravi Kumar Singh    /    Data engineering", 14, slate, True)
    label(600, 688, "github.com/mrravi07/ecommerce-pipeline", 14, blue)
    c.linkURL("https://github.com/mrravi07/ecommerce-pipeline", (598, 25, 880, 49))
    label(1150, 688, f"0{page}    /    03", 14, slate, True, True)


header(1, "LATE UPDATES", "What happens when shipping arrives after delivery?",
       "After deduplication, applying messages in file order would understate delivered order value by 23.8%.")
box(50, 177, 1100, 117, navy, 13)
for x, title, amount, color in [(78, "HIGHEST VERSION PER ORDER", total, mint),
                                (465, "LAST UNIQUE UPDATE TO ARRIVE", total-gap, white),
                                (878, "MISSED VALUE", gap, amber)]:
    label(x, 213, title, 13, sky, True)
    label(x, 263, f"{amount:,}", 39, color, True)
label(50, 342, "Delivered order value by city", 21, navy, True)
label(1150, 342, "INR", 14, slate, True, True)
for x, color, name in [(489, blue, "File order"), (628, amber, "Missed value")]:
    box(x, 330, 13, 13, color, 2)
    label(x+21, 342, name, 15, slate)
for i, (city, value) in enumerate(actual.most_common()):
    y = 376+i*37
    label(50, y+14, city, 16, navy, True)
    width = 635 / max(actual.values())
    base = (value - missed[city])*width
    box(174, y, base, 17, blue)
    box(174+base, y, missed[city]*width, 17, amber)
    label(955, y+14, f"{value:,}", 17, navy, True, True)
    label(1150, y+14, f"{missed[city]:,} missed", 15, slate, False, True)
label(50, 640, "The test delays 67 shipping messages. Pune has the largest gap at INR 1,070,453 across 10 orders.", 16, slate)
c.showPage()

header(2, "PIPELINE DESIGN", "A delayed event belongs in history",
       "Four synthetic files reproduce the statuses in a fixed snapshot. The order version determines which status wins.")
stages = [
    ("01", "Generate", "Python and CSV", "2,000 source orders", "3,078 messages"),
    ("02", "Validate", "File and row checks", "40 duplicate messages", "12 quarantined rows"),
    ("03", "Merge", "DuckDB transaction", "3,026 unique versions", "2,000 current orders"),
    ("04", "Publish", "SQL and PyArrow", "251 date and city pairs", "4 Parquet partitions"),
]
for i, (number, name, tech, first, second) in enumerate(stages):
    x = 50 + i*281
    box(x, 181, 257, 166, pale, 12)
    label(x+18, 216, number, 14, blue, True)
    label(x+52, 217, name, 22, navy, True)
    label(x+18, 251, tech, 16, blue, True)
    label(x+18, 291, first, 16)
    label(x+18, 316, second, 16)
    if i < 3:
        box(x+257, 261, 24, 3, blue)
label(50, 399, "Order #27    /    Mumbai    /    INR 191,904", 22, navy, True)
label(1150, 399, "ARRIVAL SEQUENCE", 13, slate, True, True)
box(50, 426, 1100, 139, navy, 13)
for i, (title, status, note, color) in enumerate([
    ("FILE 01     /     VERSION 1", "Placed", "Open order", sky),
    ("FILE 03     /     VERSION 3", "Delivered", "Current status", mint),
    ("FILE 04     /     VERSION 2", "Shipped", "Older version saved in history", amber),
]):
    x = 78 + i*363
    label(x, 459, title, 14, color, True)
    label(x, 505, status, 29, white, True)
    label(x, 539, note, 16, color)
label(50, 606, "The merge accepts the delayed shipping event and leaves version 3 in place. The order still contributes INR 191,904.", 17, navy)
label(50, 635, "A retry of an identical file skips the load. Conflicting statuses for the same version roll back the entire batch.", 16, slate)
c.showPage()

header(3, "RECONCILIATION", "Which orders count as delivered?",
       "The snapshot contains 2,000 orders worth INR 149,642,384. Only 271 qualify as delivered at the cutoff.")
for x, title, right in [(50, "GROUP", False), (416, "ORDERS", True), (681, "VALUE IN INR", True), (745, "RULE", False)]:
    label(x, 202, title, 14, slate, True, right)
rules = {"Scheduled": "Dated after 21 December",
         "Open": "Placed or shipped by the cutoff",
         "Cancelled": "Cancelled by the cutoff", "Delivered": "Delivered by the cutoff"}
for i, (key, rule) in enumerate(rules.items()):
    y = 222+i*53
    color = green if key == "Delivered" else navy
    box(50, y, 1100, 51, "#DFF6EF" if key == "Delivered" else pale)
    label(66, y+32, key, 18, color, True)
    label(416, y+32, f"{counts[key]:,}", 18, color, True, True)
    label(681, y+32, f"{values[key]:,}", 18, color, True, True)
    label(745, y+32, rule, 17, color)
label(50, 465, "The source labels 256 future orders as delivered. The date rule keeps their INR 19,723,150 in the scheduled group.", 17, slate)
box(50, 498, 1100, 130, navy, 13)
for x, title, first, second in [(75, "5 SQL checks", "Zero discrepancies across status,", "value, history, batches and daily totals."),
                                (451, "2,000 Parquet rows", "PyArrow matched every ID, group", "and amount to the source CSV."),
                                (810, "4 files replayed", "The loader skipped every file.", "All seven CSVs stayed identical.")]:
    label(x, 538, title, 23, mint, True)
    label(x, 574, first, 16, white)
    label(x, 599, second, 16, white)
c.showPage()
c.save()
