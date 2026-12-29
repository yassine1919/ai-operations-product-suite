-- ============================================================================
-- app/schema.sql
-- Purpose : SQLite DDL for TVDE FleetFlow working prototype
-- Engine  : SQLite 3 (Python standard library sqlite3)
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS settlements;
DROP TABLE IF EXISTS expenses;
DROP TABLE IF EXISTS trips;
DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS drivers;

CREATE TABLE drivers (
    driver_id             TEXT PRIMARY KEY,
    settlement_model      TEXT NOT NULL CHECK (settlement_model IN ('COMMISSION_SPLIT', 'FIXED_LEASE')),
    commission_split_pct  REAL NOT NULL DEFAULT 0.0,
    weekly_lease_eur      REAL NOT NULL DEFAULT 0.0,
    assigned_vehicle_id   TEXT NOT NULL
);

CREATE TABLE vehicles (
    vehicle_id            TEXT PRIMARY KEY,
    plate_code            TEXT NOT NULL UNIQUE,
    fuel_type             TEXT NOT NULL CHECK (fuel_type IN ('HYBRID', 'EV', 'DIESEL'))
);

CREATE TABLE trips (
    trip_id               TEXT PRIMARY KEY,
    source_system         TEXT NOT NULL CHECK (source_system IN ('UBER', 'BOLT')),
    driver_id             TEXT NOT NULL REFERENCES drivers(driver_id),
    vehicle_id            TEXT NOT NULL REFERENCES vehicles(vehicle_id),
    iso_week              TEXT NOT NULL,
    trip_date             TEXT NOT NULL,
    trip_start_utc        TEXT NOT NULL,
    trip_end_utc          TEXT NOT NULL,
    lisbon_zone           TEXT NOT NULL,
    duration_minutes      REAL NOT NULL,
    distance_km           REAL NOT NULL,
    surge_multiplier      REAL NOT NULL DEFAULT 1.0,
    gross_fare_eur        REAL NOT NULL,
    platform_fee_eur      REAL NOT NULL,
    toll_reimbursement_eur REAL NOT NULL DEFAULT 0.0,
    tip_eur               REAL NOT NULL DEFAULT 0.0,
    net_payout_eur        REAL NOT NULL
);

CREATE TABLE expenses (
    expense_id            TEXT PRIMARY KEY,
    source_system         TEXT NOT NULL CHECK (source_system IN ('PRIO', 'VIAVERDE', 'AUCHAN')),
    vehicle_id            TEXT NOT NULL REFERENCES vehicles(vehicle_id),
    iso_week              TEXT NOT NULL,
    expense_date          TEXT NOT NULL,
    tx_timestamp_utc      TEXT NOT NULL,
    category_code         TEXT NOT NULL,
    liters                REAL,
    gross_amount_eur      REAL NOT NULL,
    iva_rate_pct          REAL NOT NULL,
    is_trip_matched       INTEGER NOT NULL DEFAULT 0 CHECK (is_trip_matched IN (0, 1))
);

CREATE TABLE settlements (
    settlement_id           TEXT PRIMARY KEY,
    iso_week                TEXT NOT NULL,
    driver_id               TEXT NOT NULL REFERENCES drivers(driver_id),
    trip_count              INTEGER NOT NULL,
    gross_fare_eur          REAL NOT NULL,
    platform_fee_eur        REAL NOT NULL,
    toll_reimbursement_eur  REAL NOT NULL,
    net_platform_payout_eur REAL NOT NULL,
    fuel_cost_eur           REAL NOT NULL,
    in_trip_toll_eur        REAL NOT NULL,
    deadhead_toll_cost_eur  REAL NOT NULL,
    maintenance_cost_eur    REAL NOT NULL,
    driver_net_pay_eur      REAL NOT NULL,
    operator_margin_eur     REAL NOT NULL,
    discrepancy_eur         REAL NOT NULL,
    has_discrepancy         INTEGER NOT NULL CHECK (has_discrepancy IN (0, 1)),
    discrepancy_reason_code TEXT NOT NULL,
    UNIQUE (iso_week, driver_id)
);
