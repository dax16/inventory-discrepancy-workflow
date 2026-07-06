import csv
import random
from datetime import datetime, timedelta

random.seed(42)

N = 300  # number of SKUs in the master WMS export

warehouses = ["WH-A", "WH-B", "WH-C", "WH-D"]
categories = ["Fasteners", "Electrical", "Packaging", "Hand Tools", "Safety Gear",
              "Cleaning Supplies", "Pallets & Containers", "Adhesives", "Lubricants", "Hardware"]
product_words_a = ["Steel", "Industrial", "Heavy-Duty", "Standard", "Premium", "Commercial", "Bulk", "Multi-Pack"]
product_words_b = ["Bolt", "Connector", "Box", "Wrench", "Gloves", "Cleaner", "Bin", "Tape", "Oil", "Bracket"]

staff_names = ["R. Singh", "M. Chen", "A. Okafor", "J. Silva", "T. Brar", "L. Wong", "D. Costa", "P. Nair"]

def rand_date(start_days_ago=30, end_days_ago=1):
    d = random.randint(end_days_ago, start_days_ago)
    return (datetime(2026, 6, 30) - timedelta(days=d)).strftime("%Y-%m-%d")

# ---------- 1. Build WMS_Export.csv (system of record) ----------
wms_rows = []
for i in range(1, N + 1):
    sku = f"SKU-{1000 + i}"
    product = f"{random.choice(product_words_a)} {random.choice(product_words_b)}"
    category = random.choice(categories)
    location = f"{random.choice(warehouses)}-{random.randint(1,20):02d}"
    expected_qty = random.randint(5, 500)
    last_updated = rand_date(30, 3)
    wms_rows.append({
        "SKU": sku,
        "ProductName": product,
        "Category": category,
        "Location": location,
        "ExpectedQty": expected_qty,
        "LastUpdated": last_updated
    })

# ---------- 2. Build CycleCount_Manual.csv (physical count, imperfect) ----------
answer_key = []
count_rows = []

# Decide which SKUs get which treatment
skus = [r["SKU"] for r in wms_rows]
random.shuffle(skus)

n_missing = 15          # SKUs never counted (missing from count sheet entirely)
n_qty_mismatch_small = 40   # small variance (+/- 1-5) - normal counting drift
n_qty_mismatch_large = 20   # large variance (systemic issue)
n_duplicate = 12        # SKUs counted twice with conflicting values
n_blank_actual = 10     # row exists but ActualQty is blank
n_outlier = 8            # negative or absurd qty (data entry error)
n_location_mismatch = 10 # counted at a different location than WMS says

idx = 0
missing_skus = set(skus[idx: idx + n_missing]); idx += n_missing
mismatch_small_skus = skus[idx: idx + n_qty_mismatch_small]; idx += n_qty_mismatch_small
mismatch_large_skus = skus[idx: idx + n_qty_mismatch_large]; idx += n_qty_mismatch_large
duplicate_skus = skus[idx: idx + n_duplicate]; idx += n_duplicate
blank_skus = skus[idx: idx + n_blank_actual]; idx += n_blank_actual
outlier_skus = skus[idx: idx + n_outlier]; idx += n_outlier
loc_mismatch_skus = skus[idx: idx + n_location_mismatch]; idx += n_location_mismatch

wms_lookup = {r["SKU"]: r for r in wms_rows}

for r in wms_rows:
    sku = r["SKU"]
    location = r["Location"]
    expected = r["ExpectedQty"]

    if sku in missing_skus:
        # No count row at all -- logged in answer key only
        answer_key.append({"SKU": sku, "DiscrepancyType": "Missing Count (never counted)",
                            "Detail": f"Expected {expected}, no CycleCount row exists"})
        continue

    if sku in mismatch_small_skus:
        actual = expected + random.choice([-5,-4,-3,-2,-1,1,2,3,4,5])
        actual = max(actual, 0)
        answer_key.append({"SKU": sku, "DiscrepancyType": "Qty Mismatch (small)",
                            "Detail": f"Expected {expected}, Actual {actual}, Variance {actual-expected}"})
        count_rows.append({"SKU": sku, "Location": location, "ActualQty": actual,
                            "CountedBy": random.choice(staff_names), "CountDate": rand_date(5,1)})
        continue

    if sku in mismatch_large_skus:
        variance = random.choice([-1,1]) * random.randint(20, 150)
        actual = max(expected + variance, 0)
        answer_key.append({"SKU": sku, "DiscrepancyType": "Qty Mismatch (large)",
                            "Detail": f"Expected {expected}, Actual {actual}, Variance {actual-expected}"})
        count_rows.append({"SKU": sku, "Location": location, "ActualQty": actual,
                            "CountedBy": random.choice(staff_names), "CountDate": rand_date(5,1)})
        continue

    if sku in duplicate_skus:
        actual1 = expected
        actual2 = expected + random.choice([-10,-8,10,8,15])
        cb1, cb2 = random.sample(staff_names, 2)
        d1, d2 = rand_date(5,3), rand_date(2,1)
        count_rows.append({"SKU": sku, "Location": location, "ActualQty": actual1,
                            "CountedBy": cb1, "CountDate": d1})
        count_rows.append({"SKU": sku, "Location": location, "ActualQty": actual2,
                            "CountedBy": cb2, "CountDate": d2})
        answer_key.append({"SKU": sku, "DiscrepancyType": "Duplicate Count Entry",
                            "Detail": f"Counted twice: {actual1} by {cb1} on {d1}, and {actual2} by {cb2} on {d2}"})
        continue

    if sku in blank_skus:
        count_rows.append({"SKU": sku, "Location": location, "ActualQty": "",
                            "CountedBy": random.choice(staff_names), "CountDate": rand_date(5,1)})
        answer_key.append({"SKU": sku, "DiscrepancyType": "Missing Value (blank ActualQty)",
                            "Detail": "Count row exists but ActualQty was left blank"})
        continue

    if sku in outlier_skus:
        actual = random.choice([-random.randint(1,20), random.randint(5000, 9999)])
        count_rows.append({"SKU": sku, "Location": location, "ActualQty": actual,
                            "CountedBy": random.choice(staff_names), "CountDate": rand_date(5,1)})
        answer_key.append({"SKU": sku, "DiscrepancyType": "Outlier / Data Entry Error",
                            "Detail": f"Implausible ActualQty value: {actual} (Expected {expected})"})
        continue

    if sku in loc_mismatch_skus:
        wrong_location = f"{random.choice(warehouses)}-{random.randint(1,20):02d}"
        while wrong_location == location:
            wrong_location = f"{random.choice(warehouses)}-{random.randint(1,20):02d}"
        count_rows.append({"SKU": sku, "Location": wrong_location, "ActualQty": expected,
                            "CountedBy": random.choice(staff_names), "CountDate": rand_date(5,1)})
        answer_key.append({"SKU": sku, "DiscrepancyType": "Location Mismatch",
                            "Detail": f"WMS says {location}, counted at {wrong_location}"})
        continue

    # Clean match -- no discrepancy
    count_rows.append({"SKU": sku, "Location": location, "ActualQty": expected,
                        "CountedBy": random.choice(staff_names), "CountDate": rand_date(5,1)})

random.shuffle(count_rows)

# ---------- 3. Write files ----------
with open("WMS_Export.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["SKU","ProductName","Category","Location","ExpectedQty","LastUpdated"])
    w.writeheader()
    w.writerows(wms_rows)

with open("CycleCount_Manual.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["SKU","Location","ActualQty","CountedBy","CountDate"])
    w.writeheader()
    w.writerows(count_rows)

with open("AnswerKey.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["SKU","DiscrepancyType","Detail"])
    w.writeheader()
    w.writerows(answer_key)

print(f"WMS_Export rows: {len(wms_rows)}")
print(f"CycleCount_Manual rows: {len(count_rows)}")
print(f"AnswerKey entries: {len(answer_key)}")
print(f"Clean (no discrepancy) SKUs: {N - len(answer_key)}")
