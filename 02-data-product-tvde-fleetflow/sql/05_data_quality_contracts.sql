-- ============================================================================
-- 05_data_quality_contracts.sql
-- Purpose : Automated SQL Data Quality Assertions (Nulls, Positive Values,
--           Referential Integrity, and < 24h Freshness SLA)
-- Engine  : PostgreSQL 13+
-- ============================================================================

SELECT
    check_name,
    failed_rows,
    CASE WHEN failed_rows = 0 THEN 'PASS' ELSE 'FAIL' END AS contract_status
FROM (
    -- 1. Null Check: Critical keys and financial amounts in fact_trips
    SELECT
        'DQ_01_FACT_TRIPS_NOT_NULL' AS check_name,
        COUNT(*) AS failed_rows
    FROM fact_trips
    WHERE driver_sk IS NULL
       OR vehicle_sk IS NULL
       OR date_sk IS NULL
       OR net_payout_eur IS NULL

    UNION ALL

    -- 2. Positive Fare & Duration Check in fact_trips
    SELECT
        'DQ_02_POSITIVE_FARE_AND_DURATION' AS check_name,
        COUNT(*) AS failed_rows
    FROM fact_trips
    WHERE gross_fare_eur <= 0
       OR duration_minutes <= 0

    UNION ALL

    -- 3. Positive Fuel Liters & Expense Amounts in fact_expenses
    SELECT
        'DQ_03_POSITIVE_EXPENSE_AND_LITERS' AS check_name,
        COUNT(*) AS failed_rows
    FROM fact_expenses
    WHERE gross_amount_eur <= 0
       OR (liters IS NOT NULL AND liters <= 0)

    UNION ALL

    -- 4. Referential Integrity: No orphan driver/vehicle keys in reconciliation
    SELECT
        'DQ_04_RECONCILIATION_REFERENTIAL_INTEGRITY' AS check_name,
        COUNT(*) AS failed_rows
    FROM fact_daily_driver_reconciliation r
    LEFT JOIN dim_driver d ON r.driver_sk = d.driver_sk
    LEFT JOIN dim_date dt  ON r.date_sk = dt.date_sk
    WHERE d.driver_sk IS NULL
       OR dt.date_sk IS NULL

    UNION ALL

    -- 5. Freshness SLA Check: Latest Gold reconciliation load within 24 hours
    SELECT
        'DQ_05_GOLD_FRESHNESS_SLA_24H' AS check_name,
        CASE
            WHEN MAX(reconciled_at) >= NOW() - INTERVAL '24 hours' THEN 0
            ELSE 1
        END AS failed_rows
    FROM fact_daily_driver_reconciliation
) dq_results
ORDER BY check_name;
