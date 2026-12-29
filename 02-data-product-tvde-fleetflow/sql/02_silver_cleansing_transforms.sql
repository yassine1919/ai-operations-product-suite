-- ============================================================================
-- 02_silver_cleansing_transforms.sql
-- Purpose : Bronze -> Silver cleansing, EUR normalization, SHA-256 hashing,
--           Lisbon bounding-box validation, and ROW_NUMBER() deduplication.
-- Engine  : PostgreSQL 13+
-- ============================================================================

CREATE TABLE IF NOT EXISTS silver_trips (
    source_system           TEXT NOT NULL,
    source_trip_id          TEXT NOT NULL,
    driver_hash             TEXT NOT NULL,
    plate_code              TEXT NOT NULL,
    trip_start_utc          TIMESTAMPTZ NOT NULL,
    trip_end_utc            TIMESTAMPTZ NOT NULL,
    pickup_lat              NUMERIC(9, 6),
    pickup_lon              NUMERIC(9, 6),
    is_valid_geo            BOOLEAN NOT NULL,
    gross_fare_eur          NUMERIC(10, 2) NOT NULL,
    platform_fee_eur        NUMERIC(10, 2) NOT NULL,
    toll_reimbursement_eur  NUMERIC(10, 2) NOT NULL,
    tip_bonus_eur           NUMERIC(10, 2) NOT NULL,
    net_payout_eur          NUMERIC(10, 2) NOT NULL,
    distance_km             NUMERIC(8, 2) NOT NULL,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL,
    CONSTRAINT pk_silver_trips PRIMARY KEY (source_system, source_trip_id)
);

CREATE TABLE IF NOT EXISTS silver_expenses (
    source_system           TEXT NOT NULL,
    source_expense_id       TEXT NOT NULL,
    plate_code              TEXT NOT NULL,
    category_code           TEXT NOT NULL,
    tx_timestamp_utc        TIMESTAMPTZ NOT NULL,
    liters                  NUMERIC(8, 2),
    gross_amount_eur        NUMERIC(10, 2) NOT NULL,
    iva_rate_pct            NUMERIC(5, 2) NOT NULL,
    net_excl_iva_eur        NUMERIC(10, 2) NOT NULL,
    iva_amount_eur          NUMERIC(10, 2) NOT NULL,
    is_trip_matched         BOOLEAN NOT NULL DEFAULT FALSE,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL,
    CONSTRAINT pk_silver_expenses PRIMARY KEY (source_system, source_expense_id)
);

-- 1. Cleanse & Deduplicate Trips (Uber + Bolt) into silver_trips
WITH unified_raw_trips AS (
    SELECT
        'UBER' AS source_system,
        trip_uuid AS source_trip_id,
        encode(sha256(convert_to(driver_external_id, 'UTF8')), 'hex') AS driver_hash,
        UPPER(REGEXP_REPLACE(vehicle_plate_raw, '[^A-Za-z0-9]', '', 'g')) AS plate_code,
        (trip_start_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS trip_start_utc,
        (trip_end_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS trip_end_utc,
        NULLIF(pickup_lat_raw, '')::NUMERIC(9, 6) AS pickup_lat,
        NULLIF(pickup_lon_raw, '')::NUMERIC(9, 6) AS pickup_lon,
        REPLACE(REGEXP_REPLACE(gross_fare_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS gross_fare_eur,
        REPLACE(REGEXP_REPLACE(platform_fee_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS platform_fee_eur,
        REPLACE(REGEXP_REPLACE(toll_reimbursement_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS toll_reimbursement_eur,
        REPLACE(REGEXP_REPLACE(tip_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS tip_bonus_eur,
        REPLACE(REGEXP_REPLACE(net_payout_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS net_payout_eur,
        COALESCE(REPLACE(NULLIF(distance_km_raw, ''), ',', '.')::NUMERIC(8, 2), 0.00) AS distance_km,
        ingestion_timestamp
    FROM bronze_uber_trips

    UNION ALL

    SELECT
        'BOLT' AS source_system,
        order_id AS source_trip_id,
        encode(sha256(convert_to(driver_external_id, 'UTF8')), 'hex') AS driver_hash,
        UPPER(REGEXP_REPLACE(vehicle_plate_raw, '[^A-Za-z0-9]', '', 'g')) AS plate_code,
        (trip_start_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS trip_start_utc,
        (trip_end_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS trip_end_utc,
        NULLIF(pickup_lat_raw, '')::NUMERIC(9, 6) AS pickup_lat,
        NULLIF(pickup_lon_raw, '')::NUMERIC(9, 6) AS pickup_lon,
        REPLACE(REGEXP_REPLACE(ride_price_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS gross_fare_eur,
        REPLACE(REGEXP_REPLACE(bolt_commission_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS platform_fee_eur,
        REPLACE(REGEXP_REPLACE(toll_reimbursement_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS toll_reimbursement_eur,
        REPLACE(REGEXP_REPLACE(bonus_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS tip_bonus_eur,
        REPLACE(REGEXP_REPLACE(net_earnings_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS net_payout_eur,
        COALESCE(REPLACE(NULLIF(distance_km_raw, ''), ',', '.')::NUMERIC(8, 2), 0.00) AS distance_km,
        ingestion_timestamp
    FROM bronze_bolt_trips
),
deduplicated_trips AS (
    SELECT
        *,
        (pickup_lat BETWEEN 38.40 AND 39.00 AND pickup_lon BETWEEN -9.50 AND -8.70) AS is_valid_geo,
        ROW_NUMBER() OVER (PARTITION BY source_system, source_trip_id ORDER BY ingestion_timestamp DESC) AS rn
    FROM unified_raw_trips
)
INSERT INTO silver_trips (
    source_system, source_trip_id, driver_hash, plate_code,
    trip_start_utc, trip_end_utc, pickup_lat, pickup_lon, is_valid_geo,
    gross_fare_eur, platform_fee_eur, toll_reimbursement_eur, tip_bonus_eur,
    net_payout_eur, distance_km, ingestion_timestamp
)
SELECT
    source_system, source_trip_id, driver_hash, plate_code,
    trip_start_utc, trip_end_utc, pickup_lat, pickup_lon, COALESCE(is_valid_geo, FALSE),
    gross_fare_eur, platform_fee_eur, toll_reimbursement_eur, tip_bonus_eur,
    net_payout_eur, distance_km, ingestion_timestamp
FROM deduplicated_trips
WHERE rn = 1
ON CONFLICT (source_system, source_trip_id) DO UPDATE SET
    net_payout_eur = EXCLUDED.net_payout_eur,
    is_valid_geo   = EXCLUDED.is_valid_geo,
    ingestion_timestamp = EXCLUDED.ingestion_timestamp;

-- 2. Cleanse, Deduplicate & Match Expenses (Prio, Via Verde, Auchan)
WITH unified_raw_expenses AS (
    SELECT
        'PRIO' AS source_system,
        transaction_id AS source_expense_id,
        UPPER(REGEXP_REPLACE(vehicle_plate_raw, '[^A-Za-z0-9]', '', 'g')) AS plate_code,
        'FUEL_PRIO' AS category_code,
        (tx_timestamp_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS tx_timestamp_utc,
        REPLACE(REGEXP_REPLACE(liters_raw, '[^0-9,.]', '', 'g'), ',', '.')::NUMERIC(8, 2) AS liters,
        REPLACE(REGEXP_REPLACE(gross_amount_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS gross_amount_eur,
        REPLACE(iva_rate_raw, ',', '.')::NUMERIC(5, 2) AS iva_rate_pct,
        ingestion_timestamp
    FROM bronze_prio_fuel

    UNION ALL

    SELECT
        'VIAVERDE' AS source_system,
        passage_id AS source_expense_id,
        UPPER(REGEXP_REPLACE(vehicle_plate_raw, '[^A-Za-z0-9]', '', 'g')) AS plate_code,
        'TOLL_VIAVERDE' AS category_code,
        (passage_timestamp_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS tx_timestamp_utc,
        NULL::NUMERIC(8, 2) AS liters,
        REPLACE(REGEXP_REPLACE(amount_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS gross_amount_eur,
        REPLACE(iva_rate_raw, ',', '.')::NUMERIC(5, 2) AS iva_rate_pct,
        ingestion_timestamp
    FROM bronze_viaverde_tolls

    UNION ALL

    SELECT
        'AUCHAN' AS source_system,
        receipt_id AS source_expense_id,
        UPPER(REGEXP_REPLACE(vehicle_plate_raw, '[^A-Za-z0-9]', '', 'g')) AS plate_code,
        expense_type_raw AS category_code,
        (tx_timestamp_raw::TIMESTAMP AT TIME ZONE 'Europe/Lisbon') AS tx_timestamp_utc,
        NULL::NUMERIC(8, 2) AS liters,
        REPLACE(REGEXP_REPLACE(gross_amount_raw, '[^0-9,-]', '', 'g'), ',', '.')::NUMERIC(10, 2) AS gross_amount_eur,
        REPLACE(iva_rate_raw, ',', '.')::NUMERIC(5, 2) AS iva_rate_pct,
        ingestion_timestamp
    FROM bronze_auchan_expenses
),
deduplicated_expenses AS (
    SELECT
        e.*,
        ROUND(e.gross_amount_eur / (1.0 + e.iva_rate_pct / 100.0), 2) AS net_excl_iva_eur,
        ROUND(e.gross_amount_eur - (e.gross_amount_eur / (1.0 + e.iva_rate_pct / 100.0)), 2) AS iva_amount_eur,
        EXISTS (
            SELECT 1 FROM silver_trips t
            WHERE e.category_code = 'TOLL_VIAVERDE'
              AND t.plate_code = e.plate_code
              AND e.tx_timestamp_utc BETWEEN t.trip_start_utc AND t.trip_end_utc
        ) AS is_trip_matched,
        ROW_NUMBER() OVER (PARTITION BY e.source_system, e.source_expense_id ORDER BY e.ingestion_timestamp DESC) AS rn
    FROM unified_raw_expenses e
)
INSERT INTO silver_expenses (
    source_system, source_expense_id, plate_code, category_code, tx_timestamp_utc,
    liters, gross_amount_eur, iva_rate_pct, net_excl_iva_eur, iva_amount_eur,
    is_trip_matched, ingestion_timestamp
)
SELECT
    source_system, source_expense_id, plate_code, category_code, tx_timestamp_utc,
    liters, gross_amount_eur, iva_rate_pct, net_excl_iva_eur, iva_amount_eur,
    is_trip_matched, ingestion_timestamp
FROM deduplicated_expenses
WHERE rn = 1
ON CONFLICT (source_system, source_expense_id) DO UPDATE SET
    is_trip_matched     = EXCLUDED.is_trip_matched,
    gross_amount_eur    = EXCLUDED.gross_amount_eur,
    ingestion_timestamp = EXCLUDED.ingestion_timestamp;
