"""Synthetic Portuguese TVDE dataset generator for FleetFlow (stdlib only)."""

import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 42
START_DATE = datetime(2026, 11, 2, 0, 0, tzinfo=timezone.utc)  # Monday, 2026-W45
DAYS = 28  # 4 full Monday-Sunday weekly settlement cycles (2026-11-02 to 2026-11-29)

ZONES = [
    ("BAIXA_CHIADO", 0.24, (8.0, 18.0), 0.05),
    ("MARQUES_POMBAL", 0.22, (9.0, 20.0), 0.05),
    ("PARQUE_NACOES", 0.18, (10.0, 22.0), 0.15),
    ("CASCAIS_CORRIDOR", 0.12, (14.0, 25.0), 0.55),
    ("ALMADA_SUL", 0.10, (12.0, 24.0), 0.70),
    ("LIS_AIRPORT", 0.14, (25.0, 40.0), 0.35),
]


def iso_week_label(dt: datetime) -> str:
    year, week, _ = dt.isocalendar()
    return f"{year}-W{week:02d}"


def main() -> None:
    rng = random.Random(SEED)
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. Vehicles (12)
    fuel_types = ["HYBRID", "EV", "DIESEL"]
    vehicles = []
    for i in range(1, 13):
        vehicles.append({
            "vehicle_id": f"vehicle_{i:03d}",
            "plate_code": f"AA-{i:02d}-SYN",
            "fuel_type": fuel_types[(i - 1) % len(fuel_types)],
        })

    # 2. Drivers (15)
    drivers = []
    for i in range(1, 16):
        is_split = i <= 10
        drivers.append({
            "driver_id": f"driver_{i:03d}",
            "settlement_model": "COMMISSION_SPLIT" if is_split else "FIXED_LEASE",
            "commission_split_pct": 60.0 if is_split else 0.0,
            "weekly_lease_eur": 0.0 if is_split else 245.0,
            "assigned_vehicle_id": vehicles[(i - 1) % len(vehicles)]["vehicle_id"],
        })

    # 3. Trips (1,680 trips: 60/day across 28 days) & In-Trip Via Verde Tolls
    trips = []
    expenses = []
    zone_names = [z[0] for z in ZONES]
    zone_weights = [z[1] for z in ZONES]
    zone_map = {z[0]: (z[2], z[3]) for z in ZONES}

    trip_counter = 1
    expense_counter = 1

    for day_idx in range(DAYS):
        day_dt = START_DATE + timedelta(days=day_idx)
        week_str = iso_week_label(day_dt)
        date_str = day_dt.strftime("%Y-%m-%d")
        veh_cursor = {v["vehicle_id"]: day_dt + timedelta(hours=6, minutes=rng.randint(0, 45)) for v in vehicles}

        for i_trip in range(60):
            drv = drivers[(day_idx * 60 + i_trip) % len(drivers)]
            veh_id = drv["assigned_vehicle_id"]
            source = "UBER" if rng.random() < 0.55 else "BOLT"
            zone = rng.choices(zone_names, weights=zone_weights, k=1)[0]
            fare_range, toll_prob = zone_map[zone]

            duration_min = round(rng.uniform(12.0, 42.0), 2)
            start_dt = veh_cursor[veh_id]
            end_dt = start_dt + timedelta(minutes=duration_min)
            veh_cursor[veh_id] = end_dt + timedelta(minutes=rng.randint(25, 95))

            surge = rng.choices([1.0, 1.2, 1.4, 1.6], weights=[0.75, 0.15, 0.07, 0.03], k=1)[0]
            base_fare = rng.uniform(*fare_range)
            gross_fare = round(base_fare * surge, 2)
            platform_fee = round(gross_fare * 0.25, 2)
            tip = round(rng.uniform(1.0, 4.0), 2) if rng.random() < 0.20 else 0.0

            toll_reimb = 0.0
            if rng.random() < toll_prob:
                toll_reimb = round(rng.uniform(1.40, 2.80), 2)
                toll_dt = start_dt + timedelta(minutes=duration_min * 0.5)
                expenses.append({
                    "expense_id": f"EXP_{expense_counter:05d}",
                    "source_system": "VIAVERDE",
                    "vehicle_id": veh_id,
                    "iso_week": week_str,
                    "expense_date": date_str,
                    "tx_timestamp_utc": toll_dt.isoformat(),
                    "category_code": "TOLL_VIAVERDE",
                    "liters": "",
                    "gross_amount_eur": f"{toll_reimb:.2f}",
                    "iva_rate_pct": "23.00",
                })
                expense_counter += 1

            net_payout = round(gross_fare - platform_fee + toll_reimb + tip, 2)

            # Inject 1 intentional platform payout variance (> EUR 0.05) for audit verification
            if trip_counter == 105:
                net_payout = round(net_payout - 1.50, 2)

            # Inject 1 intentional toll pass-through variance (> EUR 0.05)
            if trip_counter == 410 and toll_reimb == 0.0:
                toll_reimb = 2.15
                net_payout = round(net_payout + 2.15, 2)

            distance_km = round(duration_min * rng.uniform(0.35, 0.65), 2)

            trips.append({
                "trip_id": f"TRP_{trip_counter:05d}",
                "source_system": source,
                "driver_id": drv["driver_id"],
                "vehicle_id": veh_id,
                "iso_week": week_str,
                "trip_date": date_str,
                "trip_start_utc": start_dt.isoformat(),
                "trip_end_utc": end_dt.isoformat(),
                "lisbon_zone": zone,
                "duration_minutes": f"{duration_min:.2f}",
                "distance_km": f"{distance_km:.2f}",
                "surge_multiplier": f"{surge:.2f}",
                "gross_fare_eur": f"{gross_fare:.2f}",
                "platform_fee_eur": f"{platform_fee:.2f}",
                "toll_reimbursement_eur": f"{toll_reimb:.2f}",
                "tip_eur": f"{tip:.2f}",
                "net_payout_eur": f"{net_payout:.2f}",
            })
            trip_counter += 1

    # 4. Fuel / Charging (Prio), Deadhead Tolls (Via Verde), and Maintenance (Auchan)
    for week_idx in range(4):
        week_start = START_DATE + timedelta(days=week_idx * 7)
        week_str = iso_week_label(week_start)

        for veh in vehicles:
            # 2-3 fuel/charging events per vehicle per week
            for _ in range(rng.randint(2, 3)):
                ev_dt = week_start + timedelta(days=rng.randint(0, 6), hours=rng.randint(7, 21))
                if veh["fuel_type"] == "EV":
                    liters = round(rng.uniform(28.0, 48.0), 2)  # kWh equivalent
                    gross_amt = round(liters * 0.34, 2)
                else:
                    liters = round(rng.uniform(22.0, 42.0), 2)
                    gross_amt = round(liters * rng.uniform(1.62, 1.78), 2)
                expenses.append({
                    "expense_id": f"EXP_{expense_counter:05d}",
                    "source_system": "PRIO",
                    "vehicle_id": veh["vehicle_id"],
                    "iso_week": week_str,
                    "expense_date": ev_dt.strftime("%Y-%m-%d"),
                    "tx_timestamp_utc": ev_dt.isoformat(),
                    "category_code": "FUEL_PRIO",
                    "liters": f"{liters:.2f}",
                    "gross_amount_eur": f"{gross_amt:.2f}",
                    "iva_rate_pct": "23.00",
                })
                expense_counter += 1

            # 1-2 deadhead Via Verde tolls per vehicle per week (at 03:00-04:00 UTC outside active trips)
            for _ in range(rng.randint(1, 2)):
                dh_dt = week_start + timedelta(days=rng.randint(0, 6), hours=3, minutes=rng.randint(0, 55))
                toll_amt = round(rng.uniform(1.55, 2.95), 2)
                expenses.append({
                    "expense_id": f"EXP_{expense_counter:05d}",
                    "source_system": "VIAVERDE",
                    "vehicle_id": veh["vehicle_id"],
                    "iso_week": week_str,
                    "expense_date": dh_dt.strftime("%Y-%m-%d"),
                    "tx_timestamp_utc": dh_dt.isoformat(),
                    "category_code": "TOLL_VIAVERDE",
                    "liters": "",
                    "gross_amount_eur": f"{toll_amt:.2f}",
                    "iva_rate_pct": "23.00",
                })
                expense_counter += 1

            # Weekly car wash / maintenance (Auchan)
            wash_dt = week_start + timedelta(days=6, hours=18)
            is_maint = rng.random() < 0.15
            expenses.append({
                "expense_id": f"EXP_{expense_counter:05d}",
                "source_system": "AUCHAN",
                "vehicle_id": veh["vehicle_id"],
                "iso_week": week_str,
                "expense_date": wash_dt.strftime("%Y-%m-%d"),
                "tx_timestamp_utc": wash_dt.isoformat(),
                "category_code": "MAINT_AUCHAN" if is_maint else "CARWASH_AUCHAN",
                "liters": "",
                "gross_amount_eur": f"{round(rng.uniform(45.0, 95.0), 2) if is_maint else 9.50:.2f}",
                "iva_rate_pct": "23.00",
            })
            expense_counter += 1

    # Write CSV files
    def write_csv(filename: str, rows: list) -> None:
        path = data_dir / filename
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    write_csv("vehicles.csv", vehicles)
    write_csv("drivers.csv", drivers)
    write_csv("trips.csv", trips)
    write_csv("expenses.csv", expenses)

    print(
        f"Generated synthetic data in {data_dir}: "
        f"{len(drivers)} drivers, {len(vehicles)} vehicles, "
        f"{len(trips)} trips, {len(expenses)} expenses (2026-11-02 to 2026-11-29)."
    )


if __name__ == "__main__":
    main()
