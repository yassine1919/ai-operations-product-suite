-- ============================================================================
-- 03_gold_star_schema_ddl.sql
-- Purpose : Gold Star Schema (SCD Type 2 Dimensions + Fact Tables)
-- Engine  : PostgreSQL 13+
-- ============================================================================

CREATE TABLE IF NOT EXISTS dim_driver (
    driver_sk               SERIAL PRIMARY KEY,
    driver_hash             TEXT NOT NULL,
    driver_code             TEXT NOT NULL,
    settlement_model        TEXT NOT NULL CHECK (settlement_model IN ('COMMISSION_SPLIT', 'FIXED_LEASE')),
    commission_split_pct    NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    daily_lease_eur         NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    effective_from          DATE NOT NULL,
    effective_to            DATE NOT NULL DEFAULT DATE '9999-12-31',
    is_current              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_dim_driver_scd UNIQUE (driver_hash, effective_from)
);

CREATE TABLE IF NOT EXISTS dim_vehicle (
    vehicle_sk              SERIAL PRIMARY KEY,
    plate_code              TEXT NOT NULL,
    assigned_driver_hash    TEXT NOT NULL,
    fuel_type               TEXT NOT NULL CHECK (fuel_type IN ('HYBRID', 'EV', 'DIESEL')),
    effective_from          DATE NOT NULL,
    effective_to            DATE NOT NULL DEFAULT DATE '9999-12-31',
    is_current              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_dim_vehicle_scd UNIQUE (plate_code, effective_from)
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_sk                 INTEGER PRIMARY KEY, -- YYYYMMDD
    full_date               DATE NOT NULL UNIQUE,
    iso_week                INTEGER NOT NULL,
    iso_year                INTEGER NOT NULL,
    day_of_week_name        TEXT NOT NULL,
    is_weekend              BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_expense_category (
    category_sk             SERIAL PRIMARY KEY,
    category_code           TEXT NOT NULL UNIQUE,
    category_name           TEXT NOT NULL,
    iva_rate_pct            NUMERIC(5, 2) NOT NULL,
    is_pass_through_eligible BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS fact_trips (
    trip_sk                 BIGSERIAL PRIMARY KEY,
    source_system           TEXT NOT NULL,
    source_trip_id          TEXT NOT NULL,
    driver_sk               INTEGER NOT NULL REFERENCES dim_driver(driver_sk),
    vehicle_sk              INTEGER NOT NULL REFERENCES dim_vehicle(vehicle_sk),
    date_sk                 INTEGER NOT NULL REFERENCES dim_date(date_sk),
    trip_start_utc          TIMESTAMPTZ NOT NULL,
    trip_end_utc            TIMESTAMPTZ NOT NULL,
    duration_minutes        NUMERIC(8, 2) NOT NULL,
    distance_km             NUMERIC(8, 2) NOT NULL DEFAULT 0.00,
    gross_fare_eur          NUMERIC(10, 2) NOT NULL,
    platform_fee_eur        NUMERIC(10, 2) NOT NULL,
    toll_reimbursement_eur  NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    tip_bonus_eur           NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    net_payout_eur          NUMERIC(10, 2) NOT NULL,
    iva_transport_eur       NUMERIC(10, 2) NOT NULL, -- 6% Portuguese TVDE VAT
    is_valid_geo            BOOLEAN NOT NULL DEFAULT TRUE,
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_fact_trips_natural UNIQUE (source_system, source_trip_id)
);

CREATE TABLE IF NOT EXISTS fact_expenses (
    expense_sk              BIGSERIAL PRIMARY KEY,
    source_system           TEXT NOT NULL,
    source_expense_id       TEXT NOT NULL,
    vehicle_sk              INTEGER NOT NULL REFERENCES dim_vehicle(vehicle_sk),
    date_sk                 INTEGER NOT NULL REFERENCES dim_date(date_sk),
    category_sk             INTEGER NOT NULL REFERENCES dim_expense_category(category_sk),
    tx_timestamp_utc        TIMESTAMPTZ NOT NULL,
    liters                  NUMERIC(8, 2),
    gross_amount_eur        NUMERIC(10, 2) NOT NULL,
    net_excl_iva_eur        NUMERIC(10, 2) NOT NULL,
    iva_amount_eur          NUMERIC(10, 2) NOT NULL,
    is_trip_matched         BOOLEAN NOT NULL DEFAULT FALSE,
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_fact_expenses_natural UNIQUE (source_system, source_expense_id)
);

CREATE TABLE IF NOT EXISTS fact_daily_driver_reconciliation (
    reconciliation_sk       BIGSERIAL PRIMARY KEY,
    date_sk                 INTEGER NOT NULL REFERENCES dim_date(date_sk),
    driver_sk               INTEGER NOT NULL REFERENCES dim_driver(driver_sk),
    trip_count              INTEGER NOT NULL DEFAULT 0,
    gross_fare_eur          NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    platform_fee_eur        NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    toll_reimbursement_eur  NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    net_platform_payout_eur NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    fuel_cost_eur           NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    in_trip_toll_eur        NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    deadhead_toll_cost_eur  NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    other_expense_eur       NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    driver_net_pay_eur      NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    operator_margin_eur     NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    discrepancy_eur         NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    has_discrepancy         BOOLEAN NOT NULL DEFAULT FALSE,
    discrepancy_reason_code TEXT NOT NULL DEFAULT 'OK',
    reconciled_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_fact_recon_grain UNIQUE (date_sk, driver_sk)
);
