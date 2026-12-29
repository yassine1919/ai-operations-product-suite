-- ============================================================================
-- 04_reconciliation_logic.sql
-- Purpose : Load Gold facts (fact_trips, fact_expenses) and compute daily
--           driver settlement, operator margin, and discrepancy flags (> EUR 0.05)
-- Engine  : PostgreSQL 13+
-- ============================================================================

-- 1. Load fact_trips from silver_trips (joining SCD Type 2 dimensions on trip date)
INSERT INTO fact_trips (
    source_system, source_trip_id, driver_sk, vehicle_sk, date_sk,
    trip_start_utc, trip_end_utc, duration_minutes, distance_km,
    gross_fare_eur, platform_fee_eur, toll_reimbursement_eur, tip_bonus_eur,
    net_payout_eur, iva_transport_eur, is_valid_geo
)
SELECT
    s.source_system,
    s.source_trip_id,
    d.driver_sk,
    v.vehicle_sk,
    TO_CHAR(s.trip_start_utc AT TIME ZONE 'Europe/Lisbon', 'YYYYMMDD')::INTEGER AS date_sk,
    s.trip_start_utc,
    s.trip_end_utc,
    ROUND(EXTRACT(EPOCH FROM (s.trip_end_utc - s.trip_start_utc)) / 60.0, 2) AS duration_minutes,
    s.distance_km,
    s.gross_fare_eur,
    s.platform_fee_eur,
    s.toll_reimbursement_eur,
    s.tip_bonus_eur,
    s.net_payout_eur,
    ROUND(s.gross_fare_eur - (s.gross_fare_eur / 1.06), 2) AS iva_transport_eur,
    s.is_valid_geo
FROM silver_trips s
JOIN dim_driver d
  ON s.driver_hash = d.driver_hash
 AND (s.trip_start_utc AT TIME ZONE 'Europe/Lisbon')::DATE BETWEEN d.effective_from AND d.effective_to
JOIN dim_vehicle v
  ON s.plate_code = v.plate_code
 AND (s.trip_start_utc AT TIME ZONE 'Europe/Lisbon')::DATE BETWEEN v.effective_from AND v.effective_to
ON CONFLICT (source_system, source_trip_id) DO UPDATE SET
    net_payout_eur = EXCLUDED.net_payout_eur,
    loaded_at      = NOW();

-- 2. Load fact_expenses from silver_expenses
INSERT INTO fact_expenses (
    source_system, source_expense_id, vehicle_sk, date_sk, category_sk,
    tx_timestamp_utc, liters, gross_amount_eur, net_excl_iva_eur, iva_amount_eur, is_trip_matched
)
SELECT
    e.source_system,
    e.source_expense_id,
    v.vehicle_sk,
    TO_CHAR(e.tx_timestamp_utc AT TIME ZONE 'Europe/Lisbon', 'YYYYMMDD')::INTEGER AS date_sk,
    c.category_sk,
    e.tx_timestamp_utc,
    e.liters,
    e.gross_amount_eur,
    e.net_excl_iva_eur,
    e.iva_amount_eur,
    e.is_trip_matched
FROM silver_expenses e
JOIN dim_vehicle v
  ON e.plate_code = v.plate_code
 AND (e.tx_timestamp_utc AT TIME ZONE 'Europe/Lisbon')::DATE BETWEEN v.effective_from AND v.effective_to
JOIN dim_expense_category c
  ON e.category_code = c.category_code
ON CONFLICT (source_system, source_expense_id) DO UPDATE SET
    is_trip_matched = EXCLUDED.is_trip_matched,
    loaded_at       = NOW();

-- 3. Compute Daily Driver Reconciliation & Flag Discrepancies > EUR 0.05
WITH daily_trips AS (
    SELECT
        date_sk,
        driver_sk,
        COUNT(*) AS trip_count,
        SUM(gross_fare_eur) AS gross_fare_eur,
        SUM(platform_fee_eur) AS platform_fee_eur,
        SUM(toll_reimbursement_eur) AS toll_reimbursement_eur,
        SUM(tip_bonus_eur) AS tip_bonus_eur,
        SUM(net_payout_eur) AS net_platform_payout_eur,
        SUM(gross_fare_eur - platform_fee_eur + toll_reimbursement_eur + tip_bonus_eur) AS expected_net_payout_eur
    FROM fact_trips
    GROUP BY date_sk, driver_sk
),
daily_expenses AS (
    SELECT
        fe.date_sk,
        dd.driver_sk,
        SUM(CASE WHEN c.category_code = 'FUEL_PRIO' THEN fe.gross_amount_eur ELSE 0.00 END) AS fuel_cost_eur,
        SUM(CASE WHEN c.category_code = 'TOLL_VIAVERDE' AND fe.is_trip_matched = TRUE  THEN fe.gross_amount_eur ELSE 0.00 END) AS in_trip_toll_eur,
        SUM(CASE WHEN c.category_code = 'TOLL_VIAVERDE' AND fe.is_trip_matched = FALSE THEN fe.gross_amount_eur ELSE 0.00 END) AS deadhead_toll_cost_eur,
        SUM(CASE WHEN c.category_code NOT IN ('FUEL_PRIO', 'TOLL_VIAVERDE') THEN fe.gross_amount_eur ELSE 0.00 END) AS other_expense_eur
    FROM fact_expenses fe
    JOIN dim_vehicle dv ON fe.vehicle_sk = dv.vehicle_sk
    JOIN dim_driver dd  ON dv.assigned_driver_hash = dd.driver_hash
                       AND TO_DATE(fe.date_sk::TEXT, 'YYYYMMDD') BETWEEN dd.effective_from AND dd.effective_to
    JOIN dim_expense_category c ON fe.category_sk = c.category_sk
    GROUP BY fe.date_sk, dd.driver_sk
),
reconciled AS (
    SELECT
        t.date_sk,
        t.driver_sk,
        t.trip_count,
        t.gross_fare_eur,
        t.platform_fee_eur,
        t.toll_reimbursement_eur,
        t.net_platform_payout_eur,
        COALESCE(e.fuel_cost_eur, 0.00) AS fuel_cost_eur,
        COALESCE(e.in_trip_toll_eur, 0.00) AS in_trip_toll_eur,
        COALESCE(e.deadhead_toll_cost_eur, 0.00) AS deadhead_toll_cost_eur,
        COALESCE(e.other_expense_eur, 0.00) AS other_expense_eur,
        CASE
            WHEN d.settlement_model = 'COMMISSION_SPLIT' THEN
                ROUND((t.net_platform_payout_eur - COALESCE(e.fuel_cost_eur, 0.00) - COALESCE(e.deadhead_toll_cost_eur, 0.00)) * (d.commission_split_pct / 100.0), 2)
            ELSE
                ROUND(t.net_platform_payout_eur - COALESCE(e.fuel_cost_eur, 0.00) - COALESCE(e.deadhead_toll_cost_eur, 0.00) - d.daily_lease_eur, 2)
        END AS driver_net_pay_eur,
        ROUND(ABS(t.net_platform_payout_eur - t.expected_net_payout_eur), 2) AS payout_var_eur,
        ROUND(ABS(t.toll_reimbursement_eur - COALESCE(e.in_trip_toll_eur, 0.00)), 2) AS toll_var_eur
    FROM daily_trips t
    JOIN dim_driver d ON t.driver_sk = d.driver_sk
    LEFT JOIN daily_expenses e ON t.date_sk = e.date_sk AND t.driver_sk = e.driver_sk
)
INSERT INTO fact_daily_driver_reconciliation (
    date_sk, driver_sk, trip_count, gross_fare_eur, platform_fee_eur,
    toll_reimbursement_eur, net_platform_payout_eur, fuel_cost_eur,
    in_trip_toll_eur, deadhead_toll_cost_eur, other_expense_eur,
    driver_net_pay_eur, operator_margin_eur, discrepancy_eur,
    has_discrepancy, discrepancy_reason_code
)
SELECT
    r.date_sk,
    r.driver_sk,
    r.trip_count,
    r.gross_fare_eur,
    r.platform_fee_eur,
    r.toll_reimbursement_eur,
    r.net_platform_payout_eur,
    r.fuel_cost_eur,
    r.in_trip_toll_eur,
    r.deadhead_toll_cost_eur,
    r.other_expense_eur,
    r.driver_net_pay_eur,
    ROUND(r.net_platform_payout_eur - r.driver_net_pay_eur - r.fuel_cost_eur - r.deadhead_toll_cost_eur - r.other_expense_eur, 2) AS operator_margin_eur,
    (r.payout_var_eur + r.toll_var_eur) AS discrepancy_eur,
    ((r.payout_var_eur + r.toll_var_eur) > 0.05) AS has_discrepancy,
    CASE
        WHEN r.payout_var_eur > 0.05 AND r.toll_var_eur > 0.05 THEN 'MULTI_SOURCE_VARIANCE'
        WHEN r.payout_var_eur > 0.05 THEN 'PLATFORM_PAYOUT_VARIANCE'
        WHEN r.toll_var_eur > 0.05 THEN 'TOLL_PASS_THROUGH_MISMATCH'
        ELSE 'OK'
    END AS discrepancy_reason_code
FROM reconciled r
ON CONFLICT (date_sk, driver_sk) DO UPDATE SET
    trip_count              = EXCLUDED.trip_count,
    net_platform_payout_eur = EXCLUDED.net_platform_payout_eur,
    driver_net_pay_eur      = EXCLUDED.driver_net_pay_eur,
    operator_margin_eur     = EXCLUDED.operator_margin_eur,
    discrepancy_eur         = EXCLUDED.discrepancy_eur,
    has_discrepancy         = EXCLUDED.has_discrepancy,
    discrepancy_reason_code = EXCLUDED.discrepancy_reason_code,
    reconciled_at           = NOW();
