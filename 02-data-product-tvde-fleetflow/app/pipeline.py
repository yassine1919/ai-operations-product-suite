"""ELT ingestion and weekly TVDE settlement reconciliation pipeline (stdlib only)."""

import csv
import sqlite3
from pathlib import Path


def load_csv(path: Path) -> list:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    db_path = base_dir / "fleetflow.db"
    schema_path = base_dir / "schema.sql"

    if not data_dir.exists():
        raise FileNotFoundError(f"Missing {data_dir}. Run generate_data.py first.")

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    # 1. Initialize schema
    conn.executescript(schema_path.read_text(encoding="utf-8"))

    # 2. Ingest Vehicles & Drivers
    vehicles = load_csv(data_dir / "vehicles.csv")
    conn.executemany(
        "INSERT INTO vehicles (vehicle_id, plate_code, fuel_type) VALUES (:vehicle_id, :plate_code, :fuel_type)",
        vehicles,
    )

    drivers = load_csv(data_dir / "drivers.csv")
    conn.executemany(
        """
        INSERT INTO drivers (driver_id, settlement_model, commission_split_pct, weekly_lease_eur, assigned_vehicle_id)
        VALUES (:driver_id, :settlement_model, :commission_split_pct, :weekly_lease_eur, :assigned_vehicle_id)
        """,
        drivers,
    )

    # 3. Ingest Trips
    trips = load_csv(data_dir / "trips.csv")
    conn.executemany(
        """
        INSERT INTO trips (
            trip_id, source_system, driver_id, vehicle_id, iso_week, trip_date,
            trip_start_utc, trip_end_utc, lisbon_zone, duration_minutes, distance_km,
            surge_multiplier, gross_fare_eur, platform_fee_eur, toll_reimbursement_eur,
            tip_eur, net_payout_eur
        ) VALUES (
            :trip_id, :source_system, :driver_id, :vehicle_id, :iso_week, :trip_date,
            :trip_start_utc, :trip_end_utc, :lisbon_zone, :duration_minutes, :distance_km,
            :surge_multiplier, :gross_fare_eur, :platform_fee_eur, :toll_reimbursement_eur,
            :tip_eur, :net_payout_eur
        )
        """,
        trips,
    )

    # 4. Ingest Expenses & Match Via Verde Tolls against Active Trip Windows
    expenses = load_csv(data_dir / "expenses.csv")
    for row in expenses:
        row["liters"] = float(row["liters"]) if row["liters"] else None
        row["is_trip_matched"] = 0

    conn.executemany(
        """
        INSERT INTO expenses (
            expense_id, source_system, vehicle_id, iso_week, expense_date,
            tx_timestamp_utc, category_code, liters, gross_amount_eur,
            iva_rate_pct, is_trip_matched
        ) VALUES (
            :expense_id, :source_system, :vehicle_id, :iso_week, :expense_date,
            :tx_timestamp_utc, :category_code, :liters, :gross_amount_eur,
            :iva_rate_pct, :is_trip_matched
        )
        """,
        expenses,
    )

    conn.execute(
        """
        UPDATE expenses
        SET is_trip_matched = 1
        WHERE category_code = 'TOLL_VIAVERDE'
          AND EXISTS (
              SELECT 1 FROM trips t
              WHERE t.vehicle_id = expenses.vehicle_id
                AND expenses.tx_timestamp_utc BETWEEN t.trip_start_utc AND t.trip_end_utc
          )
        """
    )

    # 5. Weekly Settlement Reconciliation per (iso_week, driver_id)
    conn.execute(
        """
        WITH weekly_trips AS (
            SELECT
                iso_week,
                driver_id,
                COUNT(*) AS trip_count,
                ROUND(SUM(gross_fare_eur), 2) AS gross_fare_eur,
                ROUND(SUM(platform_fee_eur), 2) AS platform_fee_eur,
                ROUND(SUM(toll_reimbursement_eur), 2) AS toll_reimbursement_eur,
                ROUND(SUM(net_payout_eur), 2) AS net_platform_payout_eur,
                ROUND(SUM(gross_fare_eur - platform_fee_eur + toll_reimbursement_eur + tip_eur), 2) AS expected_net_payout_eur
            FROM trips
            GROUP BY iso_week, driver_id
        ),
        weekly_vehicle_driver_share AS (
            SELECT
                iso_week,
                vehicle_id,
                driver_id,
                COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY iso_week, vehicle_id) AS trip_share
            FROM trips
            GROUP BY iso_week, vehicle_id, driver_id
        ),
        matched_tolls_by_driver AS (
            SELECT
                e.iso_week,
                t.driver_id,
                ROUND(SUM(e.gross_amount_eur), 2) AS in_trip_toll_eur
            FROM expenses e
            JOIN trips t
              ON t.vehicle_id = e.vehicle_id
             AND e.tx_timestamp_utc BETWEEN t.trip_start_utc AND t.trip_end_utc
            WHERE e.category_code = 'TOLL_VIAVERDE'
              AND e.is_trip_matched = 1
            GROUP BY e.iso_week, t.driver_id
        ),
        shared_vehicle_expenses AS (
            SELECT
                e.iso_week,
                s.driver_id,
                ROUND(SUM(CASE WHEN e.category_code = 'FUEL_PRIO' THEN e.gross_amount_eur * s.trip_share ELSE 0.0 END), 2) AS fuel_cost_eur,
                ROUND(SUM(CASE WHEN e.category_code = 'TOLL_VIAVERDE' AND e.is_trip_matched = 0 THEN e.gross_amount_eur * s.trip_share ELSE 0.0 END), 2) AS deadhead_toll_cost_eur,
                ROUND(SUM(CASE WHEN e.category_code IN ('MAINT_AUCHAN', 'CARWASH_AUCHAN') THEN e.gross_amount_eur * s.trip_share ELSE 0.0 END), 2) AS maintenance_cost_eur
            FROM expenses e
            JOIN weekly_vehicle_driver_share s
              ON e.iso_week = s.iso_week
             AND e.vehicle_id = s.vehicle_id
            GROUP BY e.iso_week, s.driver_id
        ),
        weekly_expenses AS (
            SELECT
                COALESCE(se.iso_week, mt.iso_week) AS iso_week,
                COALESCE(se.driver_id, mt.driver_id) AS driver_id,
                COALESCE(se.fuel_cost_eur, 0.0) AS fuel_cost_eur,
                COALESCE(mt.in_trip_toll_eur, 0.0) AS in_trip_toll_eur,
                COALESCE(se.deadhead_toll_cost_eur, 0.0) AS deadhead_toll_cost_eur,
                COALESCE(se.maintenance_cost_eur, 0.0) AS maintenance_cost_eur
            FROM shared_vehicle_expenses se
            LEFT JOIN matched_tolls_by_driver mt
              ON se.iso_week = mt.iso_week AND se.driver_id = mt.driver_id
        ),
        joined AS (
            SELECT
                t.iso_week || '_' || t.driver_id AS settlement_id,
                t.iso_week,
                t.driver_id,
                t.trip_count,
                t.gross_fare_eur,
                t.platform_fee_eur,
                t.toll_reimbursement_eur,
                t.net_platform_payout_eur,
                COALESCE(e.fuel_cost_eur, 0.0) AS fuel_cost_eur,
                COALESCE(e.in_trip_toll_eur, 0.0) AS in_trip_toll_eur,
                COALESCE(e.deadhead_toll_cost_eur, 0.0) AS deadhead_toll_cost_eur,
                COALESCE(e.maintenance_cost_eur, 0.0) AS maintenance_cost_eur,
                CASE
                    WHEN d.settlement_model = 'COMMISSION_SPLIT' THEN
                        ROUND((t.net_platform_payout_eur - COALESCE(e.fuel_cost_eur, 0.0) - COALESCE(e.deadhead_toll_cost_eur, 0.0)) * (d.commission_split_pct / 100.0), 2)
                    ELSE
                        ROUND(t.net_platform_payout_eur - COALESCE(e.fuel_cost_eur, 0.0) - COALESCE(e.deadhead_toll_cost_eur, 0.0) - d.weekly_lease_eur, 2)
                END AS driver_net_pay_eur,
                ROUND(ABS(t.net_platform_payout_eur - t.expected_net_payout_eur), 2) AS payout_var_eur,
                ROUND(ABS(t.toll_reimbursement_eur - COALESCE(e.in_trip_toll_eur, 0.0)), 2) AS toll_var_eur
            FROM weekly_trips t
            JOIN drivers d ON t.driver_id = d.driver_id
            LEFT JOIN weekly_expenses e ON t.iso_week = e.iso_week AND t.driver_id = e.driver_id
        )
        INSERT INTO settlements (
            settlement_id, iso_week, driver_id, trip_count, gross_fare_eur,
            platform_fee_eur, toll_reimbursement_eur, net_platform_payout_eur,
            fuel_cost_eur, in_trip_toll_eur, deadhead_toll_cost_eur,
            maintenance_cost_eur, driver_net_pay_eur, operator_margin_eur,
            discrepancy_eur, has_discrepancy, discrepancy_reason_code
        )
        SELECT
            settlement_id,
            iso_week,
            driver_id,
            trip_count,
            gross_fare_eur,
            platform_fee_eur,
            toll_reimbursement_eur,
            net_platform_payout_eur,
            fuel_cost_eur,
            in_trip_toll_eur,
            deadhead_toll_cost_eur,
            maintenance_cost_eur,
            driver_net_pay_eur,
            ROUND(net_platform_payout_eur - driver_net_pay_eur - fuel_cost_eur - deadhead_toll_cost_eur - maintenance_cost_eur, 2) AS operator_margin_eur,
            ROUND(payout_var_eur + toll_var_eur, 2) AS discrepancy_eur,
            CASE WHEN (payout_var_eur + toll_var_eur) > 0.05 THEN 1 ELSE 0 END AS has_discrepancy,
            CASE
                WHEN payout_var_eur > 0.05 AND toll_var_eur > 0.05 THEN 'MULTI_SOURCE_VARIANCE'
                WHEN payout_var_eur > 0.05 THEN 'PLATFORM_PAYOUT_VARIANCE'
                WHEN toll_var_eur > 0.05 THEN 'TOLL_PASS_THROUGH_MISMATCH'
                ELSE 'OK'
            END AS discrepancy_reason_code
        FROM joined;
        """
    )

    conn.commit()
    counts = {
        tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        for tbl in ("drivers", "vehicles", "trips", "expenses", "settlements")
    }
    flagged = conn.execute("SELECT COUNT(*) FROM settlements WHERE has_discrepancy = 1").fetchone()[0]
    conn.close()

    print(
        f"Pipeline completed -> {db_path.name}: "
        f"drivers={counts['drivers']}, vehicles={counts['vehicles']}, "
        f"trips={counts['trips']}, expenses={counts['expenses']}, "
        f"settlements={counts['settlements']} (discrepancies_flagged={flagged})."
    )


if __name__ == "__main__":
    main()
