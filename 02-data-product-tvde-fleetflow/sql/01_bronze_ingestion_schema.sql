-- ============================================================================
-- 01_bronze_ingestion_schema.sql
-- Purpose : Raw immutable Bronze landing tables for 5 Lisbon TVDE data feeds
-- Engine  : PostgreSQL 13+
-- ============================================================================

CREATE TABLE IF NOT EXISTS bronze_uber_trips (
    id                      BIGSERIAL PRIMARY KEY,
    trip_uuid               TEXT NOT NULL,
    driver_external_id      TEXT NOT NULL,
    vehicle_plate_raw       TEXT NOT NULL,
    trip_start_raw          TEXT NOT NULL,
    trip_end_raw            TEXT NOT NULL,
    pickup_lat_raw          TEXT,
    pickup_lon_raw          TEXT,
    gross_fare_raw          TEXT NOT NULL,
    platform_fee_raw        TEXT NOT NULL,
    toll_reimbursement_raw  TEXT DEFAULT '0,00',
    tip_raw                 TEXT DEFAULT '0,00',
    net_payout_raw          TEXT NOT NULL,
    distance_km_raw         TEXT,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_file_name        TEXT NOT NULL,
    batch_id                UUID NOT NULL
);

CREATE TABLE IF NOT EXISTS bronze_bolt_trips (
    id                      BIGSERIAL PRIMARY KEY,
    order_id                TEXT NOT NULL,
    driver_external_id      TEXT NOT NULL,
    vehicle_plate_raw       TEXT NOT NULL,
    trip_start_raw          TEXT NOT NULL,
    trip_end_raw            TEXT NOT NULL,
    pickup_lat_raw          TEXT,
    pickup_lon_raw          TEXT,
    ride_price_raw          TEXT NOT NULL,
    bolt_commission_raw     TEXT NOT NULL,
    toll_reimbursement_raw  TEXT DEFAULT '0,00',
    bonus_raw               TEXT DEFAULT '0,00',
    net_earnings_raw        TEXT NOT NULL,
    distance_km_raw         TEXT,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_file_name        TEXT NOT NULL,
    batch_id                UUID NOT NULL
);

CREATE TABLE IF NOT EXISTS bronze_prio_fuel (
    id                      BIGSERIAL PRIMARY KEY,
    transaction_id          TEXT NOT NULL,
    card_number_masked      TEXT NOT NULL,
    vehicle_plate_raw       TEXT NOT NULL,
    station_name            TEXT,
    tx_timestamp_raw        TEXT NOT NULL,
    fuel_type               TEXT NOT NULL,
    liters_raw              TEXT NOT NULL,
    gross_amount_raw        TEXT NOT NULL,
    iva_rate_raw            TEXT NOT NULL DEFAULT '23.00',
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_file_name        TEXT NOT NULL,
    batch_id                UUID NOT NULL
);

CREATE TABLE IF NOT EXISTS bronze_viaverde_tolls (
    id                      BIGSERIAL PRIMARY KEY,
    passage_id              TEXT NOT NULL,
    obu_id                  TEXT NOT NULL,
    vehicle_plate_raw       TEXT NOT NULL,
    entry_plaza             TEXT,
    exit_plaza              TEXT NOT NULL,
    passage_timestamp_raw   TEXT NOT NULL,
    amount_raw              TEXT NOT NULL,
    iva_rate_raw            TEXT NOT NULL DEFAULT '23.00',
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_file_name        TEXT NOT NULL,
    batch_id                UUID NOT NULL
);

CREATE TABLE IF NOT EXISTS bronze_auchan_expenses (
    id                      BIGSERIAL PRIMARY KEY,
    receipt_id              TEXT NOT NULL,
    vehicle_plate_raw       TEXT NOT NULL,
    expense_type_raw        TEXT NOT NULL,
    merchant_name           TEXT NOT NULL,
    tx_timestamp_raw        TEXT NOT NULL,
    gross_amount_raw        TEXT NOT NULL,
    iva_rate_raw            TEXT NOT NULL DEFAULT '23.00',
    notes                   TEXT,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_file_name        TEXT NOT NULL,
    batch_id                UUID NOT NULL
);
