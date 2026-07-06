# Automated Inventory Discrepancy Detection Workflow

An end-to-end data-quality pipeline that detects and alerts on inventory discrepancies between a system-of-record export and a physical cycle count — built to close a specific skill gap identified against real job postings for Warehousing/Distribution and ICQA (Inventory Control & Quality Assurance) data analyst roles.

## What this does

1. **Simulated inventory data** — two source files representing a WMS export (system of record) and a manual cycle count, with 115 intentional, labeled discrepancies seeded across six categories.
2. **Azure SQL Database** — relational tables, loaded via `bcp`, with detection logic written in T-SQL.
3. **Power Automate** — a scheduled cloud flow reads flagged discrepancies and sends an automated email alert when any are found.
4. **Validation** — every discrepancy type was checked against a labeled answer key programmatically before being trusted: **115/115 detected, zero false positives.**

## Why Azure SQL instead of MS Access

This project was originally scoped around MS Access, per common requirements in the target job postings. Mid-project, it became clear MS Access has no macOS support, and the resulting environment friction wasn't worth it for a portfolio piece. Azure SQL Database was substituted — same relational database and query-writing skill set, cross-platform, and arguably a more common real-world pattern for cloud-connected automation. This tradeoff is documented in full in [`docs/Inventory_Discrepancy_Workflow_SOP.docx`](docs/Inventory_Discrepancy_Workflow_SOP.docx).

## Repository structure

```
data/
  WMS_Export.csv           System-of-record inventory export (300 SKUs)
  CycleCount_Manual.csv    Simulated physical cycle count (297 rows)
  AnswerKey.csv            Ground truth: every seeded discrepancy, labeled by type

scripts/
  generate_data.py         Generates the two source files + answer key with a fixed random seed

sql/
  01_create_tables.sql               Table definitions + staging-table load pattern
  02_discrepancy_detection_queries.sql   The six detection queries, run and validated individually
  03_populate_discrepancy_log.sql    Consolidated query populating the final DiscrepancyLog table

docs/
  Inventory_Discrepancy_Workflow_SOP.docx   Full SOP: architecture, detection logic, how to extend, known limitations
```

## Discrepancy types detected

| Type | Count | Detection approach |
|---|---|---|
| Missing Count | 15 | LEFT JOIN, unmatched SKU |
| Missing Value | 10 | JOIN, blank ActualQty |
| Qty Mismatch | 60 | JOIN, quantities differ |
| Outlier / Data Entry Error | 8 | Implausible quantity (negative or >2000) |
| Location Mismatch | 10 | JOIN, warehouse location differs |
| Duplicate Count Entry | 12 | GROUP BY / HAVING COUNT(*) > 1 |
| **Total** | **115** | **100% precision & recall vs. answer key** |

## Notable bugs found and fixed during development

- **Database name had a hidden leading space** (`" InventoryQC"` vs `"InventoryQC"`), causing every login attempt to fail with a misleading "login failed" error rather than a "database not found" error. Diagnosed by querying `sys.databases` directly and fixed with `ALTER DATABASE ... MODIFY NAME`.
- **`bcp` cannot cast blank strings into `INT` columns** — fixed with a staging-table load pattern (load as `VARCHAR`, then `INSERT ... SELECT` with `CASE`/`CAST` into the real, typed table).
- **Double-counting in the consolidated detection query**: SKUs with duplicate count entries were being flagged both as "Duplicate Count Entry" and, separately, as "Qty Mismatch" (since the second duplicate entry also happened to differ numerically from the expected quantity). Fixed by excluding duplicate SKUs from the Qty Mismatch branch.

## Status

Fully built and validated as of July 2026. See the SOP for known limitations and suggested extensions.
