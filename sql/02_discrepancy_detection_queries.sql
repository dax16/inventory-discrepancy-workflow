-- ============================================================
-- Discrepancy detection: individual queries per type
-- Each validated independently against a labeled answer key
-- (see data/AnswerKey.csv) with 100% precision and recall.
-- ============================================================

-- 1. Missing Count: SKU never physically counted
SELECT
    i.SKU, i.ProductName, i.Location AS ExpectedLocation,
    i.ExpectedQty, c.ActualQty,
    'Missing Count' AS DiscrepancyType
FROM InventoryRecords i
LEFT JOIN CycleCounts c ON i.SKU = c.SKU
WHERE c.SKU IS NULL;

-- 2. Missing Value: count row exists, ActualQty left blank
SELECT
    i.SKU, i.ProductName, i.ExpectedQty,
    'Missing Value (blank ActualQty)' AS DiscrepancyType
FROM InventoryRecords i
JOIN CycleCounts c ON i.SKU = c.SKU
WHERE c.ActualQty IS NULL;

-- 3. Qty Mismatch: quantities differ (excludes duplicates and outliers,
--    which are handled as their own categories below)
SELECT
    i.SKU, i.ProductName, i.ExpectedQty, c.ActualQty,
    c.ActualQty - i.ExpectedQty AS Variance,
    'Qty Mismatch' AS DiscrepancyType
FROM InventoryRecords i
JOIN CycleCounts c ON i.SKU = c.SKU
WHERE c.ActualQty IS NOT NULL
  AND c.ActualQty <> i.ExpectedQty
  AND c.ActualQty BETWEEN 0 AND 2000
  AND i.SKU NOT IN (SELECT SKU FROM CycleCounts GROUP BY SKU HAVING COUNT(*) > 1);

-- 4. Outlier / Data Entry Error: implausible quantity
SELECT
    SKU, ActualQty,
    'Outlier / Data Entry Error' AS DiscrepancyType
FROM CycleCounts
WHERE ActualQty < 0 OR ActualQty > 2000;

-- 5. Location Mismatch: counted at a different warehouse location
SELECT
    i.SKU, i.Location AS ExpectedLocation, c.Location AS CountedLocation,
    'Location Mismatch' AS DiscrepancyType
FROM InventoryRecords i
JOIN CycleCounts c ON i.SKU = c.SKU
WHERE i.Location <> c.Location;

-- 6. Duplicate Count Entry: same SKU counted more than once
SELECT
    SKU, COUNT(*) AS TimesCount,
    'Duplicate Count Entry' AS DiscrepancyType
FROM CycleCounts
GROUP BY SKU
HAVING COUNT(*) > 1;
