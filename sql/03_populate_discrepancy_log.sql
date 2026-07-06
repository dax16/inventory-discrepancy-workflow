-- ============================================================
-- Consolidated query: populates DiscrepancyLog with all six
-- discrepancy types in a single INSERT ... UNION ALL statement.
--
-- Note: duplicate SKUs are excluded from the Qty Mismatch branch.
-- Without this exclusion, a duplicate-count SKU whose second entry
-- also differs numerically from ExpectedQty would be logged twice
-- (once as "Duplicate Count Entry", once as "Qty Mismatch"). This
-- was caught during validation (127 rows returned vs. 115 expected)
-- and fixed by excluding duplicate SKUs from the Qty Mismatch check.
-- ============================================================

INSERT INTO DiscrepancyLog (SKU, DiscrepancyType, ExpectedValue, ActualValue)

SELECT i.SKU, 'Missing Count', CAST(i.ExpectedQty AS VARCHAR), NULL
FROM InventoryRecords i
LEFT JOIN CycleCounts c ON i.SKU = c.SKU
WHERE c.SKU IS NULL

UNION ALL

SELECT i.SKU, 'Missing Value (blank ActualQty)', CAST(i.ExpectedQty AS VARCHAR), NULL
FROM InventoryRecords i
JOIN CycleCounts c ON i.SKU = c.SKU
WHERE c.ActualQty IS NULL

UNION ALL

SELECT i.SKU, 'Qty Mismatch', CAST(i.ExpectedQty AS VARCHAR), CAST(c.ActualQty AS VARCHAR)
FROM InventoryRecords i
JOIN CycleCounts c ON i.SKU = c.SKU
WHERE c.ActualQty IS NOT NULL AND c.ActualQty <> i.ExpectedQty
  AND c.ActualQty BETWEEN 0 AND 2000
  AND i.SKU NOT IN (SELECT SKU FROM CycleCounts GROUP BY SKU HAVING COUNT(*) > 1)

UNION ALL

SELECT SKU, 'Outlier / Data Entry Error', NULL, CAST(ActualQty AS VARCHAR)
FROM CycleCounts
WHERE ActualQty < 0 OR ActualQty > 2000

UNION ALL

SELECT i.SKU, 'Location Mismatch', i.Location, c.Location
FROM InventoryRecords i
JOIN CycleCounts c ON i.SKU = c.SKU
WHERE i.Location <> c.Location

UNION ALL

SELECT SKU, 'Duplicate Count Entry', NULL, CAST(COUNT(*) AS VARCHAR)
FROM CycleCounts
GROUP BY SKU
HAVING COUNT(*) > 1;

-- Verification:
-- SELECT DiscrepancyType, COUNT(*) FROM DiscrepancyLog GROUP BY DiscrepancyType;
-- Expected total: 115 rows (matches data/AnswerKey.csv exactly)
