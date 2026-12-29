-- ============================================================================
-- 00_synthetic_seed_sample.sql
-- Purpose : 100% synthetic Portuguese TVDE dataset proving end-to-end execution
-- Order   : Run after 01_bronze_ingestion_schema.sql and 03_gold_star_schema_ddl.sql
-- ============================================================================

-- 1. Seed Gold Reference Dimensions (using SHA-256 hashes matching Silver logic)
INSERT INTO dim_driver (driver_hash, driver_code, settlement_model, commission_split_pct, daily_lease_eur, effective_from, effective_to, is_current)
VALUES
    (encode(sha256(convert_to('DRV_SYN_001', 'UTF8')), 'hex'), 'SYN-DRV-01', 'COMMISSION_SPLIT', 60.00, 0.00, DATE '2026-01-01', DATE '9999-12-31', TRUE),
    (encode(sha256(convert_to('DRV_SYN_002', 'UTF8')), 'hex'), 'SYN-DRV-02', 'FIXED_LEASE',      0.00, 35.00, DATE '2026-01-01', DATE '9999-12-31', TRUE)
ON CONFLICT (driver_hash, effective_from) DO NOTHING;

INSERT INTO dim_vehicle (plate_code, assigned_driver_hash, fuel_type, effective_from, effective_to, is_current)
VALUES
    ('AA01SYN', encode(sha256(convert_to('DRV_SYN_001', 'UTF8')), 'hex'), 'HYBRID', DATE '2026-01-01', DATE '9999-12-31', TRUE),
    ('BB02SYN', encode(sha256(convert_to('DRV_SYN_002', 'UTF8')), 'hex'), 'EV',     DATE '2026-01-01', DATE '9999-12-31', TRUE)
ON CONFLICT (plate_code, effective_from) DO NOTHING;

INSERT INTO dim_date (date_sk, full_date, iso_week, iso_year, day_of_week_name, is_weekend)
VALUES
    (20261228, DATE '2026-12-28', 53, 2026, 'Monday',  FALSE),
    (20261229, DATE '2026-12-29', 53, 2026, 'Tuesday', FALSE)
ON CONFLICT (date_sk) DO NOTHING;

INSERT INTO dim_expense_category (category_code, category_name, iva_rate_pct, is_pass_through_eligible)
VALUES
    ('FUEL_PRIO',      'Prio Energy Fuel & EV Charging', 23.00, FALSE),
    ('TOLL_VIAVERDE',  'Via Verde Highway & Bridge Tolls', 23.00, TRUE),
    ('MAINT_AUCHAN',   'Auchan Fleet Maintenance & Supplies', 23.00, FALSE),
    ('CARWASH_AUCHAN', 'Auchan Fleet Car Wash', 23.00, FALSE)
ON CONFLICT (category_code) DO NOTHING;

-- 2. Seed Bronze Raw Feeds (including 1 duplicate row & 1 intentional toll mismatch)
INSERT INTO bronze_uber_trips (
    trip_uuid, driver_external_id, vehicle_plate_raw, trip_start_raw, trip_end_raw,
    pickup_lat_raw, pickup_lon_raw, gross_fare_raw, platform_fee_raw,
    toll_reimbursement_raw, tip_raw, net_payout_raw, distance_km_raw,
    source_file_name, batch_id
)
VALUES
    ('UBR-SYN-1001', 'DRV_SYN_001', 'AA-01-SYN', '2026-12-28 08:15:00', '2026-12-28 08:42:00',
     '38.7223', '-9.1393', '24,00 EUR', '6,00 EUR', '1,80 EUR', '2,00 EUR', '21,80 EUR', '14.5',
     'uber_lisbon_w53.csv', '11111111-1111-1111-1111-111111111111'),
    -- Intentional duplicate export from overlapping batch to test ROW_NUMBER() dedup
    ('UBR-SYN-1001', 'DRV_SYN_001', 'AA-01-SYN', '2026-12-28 08:15:00', '2026-12-28 08:42:00',
     '38.7223', '-9.1393', '24,00 EUR', '6,00 EUR', '1,80 EUR', '2,00 EUR', '21,80 EUR', '14.5',
     'uber_lisbon_w53_retry.csv', '22222222-2222-2222-2222-222222222222'),
    ('UBR-SYN-1002', 'DRV_SYN_002', 'BB-02-SYN', '2026-12-28 10:05:00', '2026-12-28 10:35:00',
     '38.7686', '-9.0940', '32,00 EUR', '8,00 EUR', '0,00 EUR', '0,00 EUR', '24,00 EUR', '19.2',
     'uber_lisbon_w53.csv', '11111111-1111-1111-1111-111111111111');

INSERT INTO bronze_bolt_trips (
    order_id, driver_external_id, vehicle_plate_raw, trip_start_raw, trip_end_raw,
    pickup_lat_raw, pickup_lon_raw, ride_price_raw, bolt_commission_raw,
    toll_reimbursement_raw, bonus_raw, net_earnings_raw, distance_km_raw,
    source_file_name, batch_id
)
VALUES
    ('BLT-SYN-2001', 'DRV_SYN_001', 'AA-01-SYN', '2026-12-28 14:10:00', '2026-12-28 14:38:00',
     '38.7167', '-9.1333', '20,00 EUR', '5,00 EUR', '0,00 EUR', '1,50 EUR', '16,50 EUR', '11.8',
     'bolt_lisbon_w53.csv', '11111111-1111-1111-1111-111111111111'),
    -- Intentional EUR 1.20 payout variance on 2026-12-29 for reconciliation flagging test
    ('BLT-SYN-2002', 'DRV_SYN_002', 'BB-02-SYN', '2026-12-29 09:00:00', '2026-12-29 09:30:00',
     '38.7436', '-9.2302', '28,00 EUR', '7,00 EUR', '0,00 EUR', '0,00 EUR', '19,80 EUR', '16.0',
     'bolt_lisbon_w53.csv', '11111111-1111-1111-1111-111111111111');

INSERT INTO bronze_prio_fuel (
    transaction_id, card_number_masked, vehicle_plate_raw, station_name,
    tx_timestamp_raw, fuel_type, liters_raw, gross_amount_raw, iva_rate_raw,
    source_file_name, batch_id
)
VALUES
    ('PRIO-SYN-3001', '****9012', 'AA-01-SYN', 'Prio Oriente Lisboa',
     '2026-12-28 19:20:00', 'Gasolina 95', '18,50', '31,45 EUR', '23.00',
     'prio_fleet_w53.csv', '11111111-1111-1111-1111-111111111111');

INSERT INTO bronze_viaverde_tolls (
    passage_id, obu_id, vehicle_plate_raw, entry_plaza, exit_plaza,
    passage_timestamp_raw, amount_raw, iva_rate_raw,
    source_file_name, batch_id
)
VALUES
    -- Matched to UBR-SYN-1001 (08:15 - 08:42)
    ('VV-SYN-4001', 'OBU-SYN-01', 'AA-01-SYN', 'A5 Carcavelos', 'A5 Monsanto',
     '2026-12-28 08:28:00', '1,80 EUR', '23.00',
     'viaverde_w53.csv', '11111111-1111-1111-1111-111111111111'),
    -- Deadhead toll outside any active trip (fleet cost)
    ('VV-SYN-4002', 'OBU-SYN-02', 'BB-02-SYN', 'Ponte 25 Abril', 'Almada',
     '2026-12-28 11:15:00', '2,10 EUR', '23.00',
     'viaverde_w53.csv', '11111111-1111-1111-1111-111111111111');

INSERT INTO bronze_auchan_expenses (
    receipt_id, vehicle_plate_raw, expense_type_raw, merchant_name,
    tx_timestamp_raw, gross_amount_raw, iva_rate_raw, notes,
    source_file_name, batch_id
)
VALUES
    ('AUC-SYN-5001', 'AA-01-SYN', 'CARWASH_AUCHAN', 'Auchan Alfragide Auto',
     '2026-12-28 20:00:00', '8,50 EUR', '23.00', 'Weekly exterior/interior wash',
     'auchan_w53.csv', '11111111-1111-1111-1111-111111111111');
