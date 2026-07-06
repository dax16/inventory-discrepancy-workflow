-- ============================================================
-- Table creation: InventoryRecords, CycleCounts, DiscrepancyLog
-- Target: Azure SQL Database
-- ============================================================

CREATE TABLE InventoryRecords (
    SKU VARCHAR(20) PRIMARY KEY,
    ProductName VARCHAR(100),
    Category VARCHAR(50),
    Location VARCHAR(20),
    ExpectedQty INT,
    LastUpdated DATE
);

CREATE TABLE CycleCounts (
    CountID INT IDENTITY(1,1) PRIMARY KEY,
    SKU VARCHAR(20),
    Location VARCHAR(20),
    ActualQty INT NULL,
    CountedBy VARCHAR(50),
    CountDate DATE,
    FOREIGN KEY (SKU) REFERENCES InventoryRecords(SKU)
);

CREATE TABLE DiscrepancyLog (
    LogID INT IDENTITY(1,1) PRIMARY KEY,
    SKU VARCHAR(20),
    DiscrepancyType VARCHAR(50),
    ExpectedValue VARCHAR(50),
    ActualValue VARCHAR(50),
    DateFlagged DATETIME DEFAULT GETDATE(),
    Status VARCHAR(20) DEFAULT 'Open'
);

-- ------------------------------------------------------------
-- Staging table pattern used during CSV load with bcp.
-- CycleCount_Manual.csv contains intentional blank ActualQty
-- values, which bcp cannot cast directly into an INT column.
-- Load raw text into staging, then INSERT ... SELECT with
-- CAST/CASE into the real, correctly-typed table.
-- ------------------------------------------------------------

CREATE TABLE CycleCounts_Staging (
    SKU VARCHAR(20),
    Location VARCHAR(20),
    ActualQty VARCHAR(20),
    CountedBy VARCHAR(50),
    CountDate VARCHAR(20)
);

-- After loading CycleCounts_Staging via bcp:

INSERT INTO CycleCounts (SKU, Location, ActualQty, CountedBy, CountDate)
SELECT
    SKU,
    Location,
    CASE WHEN ActualQty = '' THEN NULL ELSE CAST(ActualQty AS INT) END,
    CountedBy,
    CAST(CountDate AS DATE)
FROM CycleCounts_Staging;

DROP TABLE CycleCounts_Staging;
