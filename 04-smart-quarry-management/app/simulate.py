"""Smart Quarry Management — 1-week digital-twin simulation (Python 3 stdlib only)."""

import random
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 42
START_DATE = datetime(2026, 11, 16, 6, 0, tzinfo=timezone.utc)  # Monday, 06:00 UTC
DAYS = 7
ACTIVE_HOURS_PER_DAY = 16  # 06:00 - 22:00 UTC

TRUCKS = [
    (f"TRK_{i:03d}", f"QR-{i:02d}-SYN", round(13.2 + (i % 3) * 0.4, 2), f"RFID_T{i:02d}")
    for i in range(1, 9)
]
DRIVERS = [
    (f"DRV_{i:03d}", f"RFID_D{i:02d}")
    for i in range(1, 9)
]
MATERIALS = [
    ("LIMESTONE_0_20", 0.50),
    ("GRANITE_20_40", 0.30),
    ("SAND_WASHED", 0.20),
]

SCHEMA_SQL = """
DROP TABLE IF EXISTS anomalies;
DROP TABLE IF EXISTS energy_pac3200;
DROP TABLE IF EXISTS fuel_dispense;
DROP TABLE IF EXISTS conveyor_telemetry;
DROP TABLE IF EXISTS weighbridge_events;

CREATE TABLE weighbridge_events (
    event_id        TEXT PRIMARY KEY,
    timestamp_utc   TEXT NOT NULL,
    shift_date      TEXT NOT NULL,
    truck_id        TEXT NOT NULL,
    plate_code      TEXT NOT NULL,
    driver_id       TEXT NOT NULL,
    rfid_verified   INTEGER NOT NULL CHECK (rfid_verified IN (0, 1)),
    material_grade  TEXT NOT NULL,
    tare_tonnes     REAL NOT NULL,
    gross_tonnes    REAL NOT NULL,
    net_tonnes      REAL NOT NULL
);

CREATE TABLE conveyor_telemetry (
    interval_id     TEXT PRIMARY KEY,
    timestamp_utc   TEXT NOT NULL,
    shift_date      TEXT NOT NULL,
    belt_status     TEXT NOT NULL CHECK (belt_status IN ('RUNNING', 'IDLE', 'FAULT_JAM')),
    throughput_tph  REAL NOT NULL,
    tonnes_15m      REAL NOT NULL,
    crusher_load_pct REAL NOT NULL
);

CREATE TABLE fuel_dispense (
    dispense_id     TEXT PRIMARY KEY,
    timestamp_utc   TEXT NOT NULL,
    shift_date      TEXT NOT NULL,
    equipment_id    TEXT NOT NULL,
    operator_rfid   TEXT NOT NULL,
    rfid_verified   INTEGER NOT NULL CHECK (rfid_verified IN (0, 1)),
    liters          REAL NOT NULL
);

CREATE TABLE energy_pac3200 (
    reading_id      TEXT PRIMARY KEY,
    timestamp_utc   TEXT NOT NULL,
    shift_date      TEXT NOT NULL,
    active_power_kw REAL NOT NULL,
    kwh_interval    REAL NOT NULL,
    power_factor    REAL NOT NULL,
    voltage_l1_v    REAL NOT NULL
);

CREATE TABLE anomalies (
    alarm_id        TEXT PRIMARY KEY,
    timestamp_utc   TEXT NOT NULL,
    module          TEXT NOT NULL,
    severity        TEXT NOT NULL CHECK (severity IN ('CRITICAL', 'WARNING')),
    alarm_code      TEXT NOT NULL,
    description     TEXT NOT NULL,
    metric_value    REAL NOT NULL
);
"""


def main() -> None:
    rng = random.Random(SEED)
    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "quarry.db"

    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)

    wb_rows = []
    conv_rows = []
    fuel_rows = []
    energy_rows = []
    alarm_rows = []

    alarm_seq = 1
    wb_seq = 1
    fuel_seq = 1

    def add_alarm(ts: str, module: str, severity: str, code: str, desc: str, val: float) -> None:
        nonlocal alarm_seq
        alarm_rows.append((f"ALM_{alarm_seq:04d}", ts, module, severity, code, desc, round(val, 3)))
        alarm_seq += 1

    mat_names = [m[0] for m in MATERIALS]
    mat_weights = [m[1] for m in MATERIALS]

    # 1. Simulate 15-minute intervals (7 days * 16h * 4 = 448 intervals) for Conveyor & Siemens PAC3200
    interval_seq = 1
    for day_idx in range(DAYS):
        day_start = START_DATE + timedelta(days=day_idx)
        shift_date = day_start.strftime("%Y-%m-%d")

        for step in range(ACTIVE_HOURS_PER_DAY * 4):
            ts_dt = day_start + timedelta(minutes=15 * step)
            ts = ts_dt.isoformat()

            # Conveyor state
            roll = rng.random()
            if roll < 0.014:
                status = "FAULT_JAM"
                tph = 0.0
                crusher_load = 0.0
                add_alarm(ts, "CONVEYOR", "CRITICAL", "CONVEYOR_JAM", "Primary conveyor belt jam detected", tph)
            elif roll < 0.08:
                status = "IDLE"
                tph = 0.0
                crusher_load = 12.0
            else:
                status = "RUNNING"
                if rng.random() < 0.012:
                    tph = round(rng.uniform(82.0, 105.0), 2)
                    add_alarm(ts, "CONVEYOR", "WARNING", "LOW_THROUGHPUT", "Conveyor throughput below 110 T/H", tph)
                else:
                    tph = round(rng.uniform(145.0, 215.0), 2)
                crusher_load = round(min(98.0, max(45.0, (tph / 220.0) * 90.0 + rng.gauss(0, 3.0))), 1)

            tonnes_15m = round(tph * 0.25, 2)
            conv_rows.append((f"CONV_{interval_seq:04d}", ts, shift_date, status, tph, tonnes_15m, crusher_load))

            # Siemens PAC3200 Modbus telemetry
            if status == "RUNNING":
                base_kw = 180.0 + (tph * 0.85) + rng.gauss(0.0, 12.0)
                if rng.random() < 0.008:
                    base_kw = round(rng.uniform(425.0, 465.0), 2)
                    add_alarm(ts, "ENERGY_PAC3200", "CRITICAL", "PEAK_DEMAND_SPIKE", "Active power exceeded 420 kW limit", base_kw)
                pf = round(rng.uniform(0.89, 0.96), 3)
                if rng.random() < 0.015:
                    pf = round(rng.uniform(0.76, 0.84), 3)
                    add_alarm(ts, "ENERGY_PAC3200", "WARNING", "LOW_POWER_FACTOR", "Power factor < 0.85 (reactive penalty risk)", pf)
            else:
                base_kw = round(rng.uniform(22.0, 38.0), 2)
                pf = round(rng.uniform(0.88, 0.94), 3)

            active_kw = round(base_kw, 2)
            kwh_15m = round(active_kw * 0.25, 2)
            voltage = round(rng.uniform(396.0, 405.0), 1)
            energy_rows.append((f"PAC_{interval_seq:04d}", ts, shift_date, active_kw, kwh_15m, pf, voltage))
            interval_seq += 1

        # 2. Weighbridge truck dispatches (~40/day = 280/week)
        for _ in range(40):
            trk_id, plate, nom_tare, _ = rng.choice(TRUCKS)
            drv_id, _ = rng.choice(DRIVERS)
            wb_dt = day_start + timedelta(minutes=rng.randint(10, ACTIVE_HOURS_PER_DAY * 60 - 10))
            ts = wb_dt.isoformat()
            mat = rng.choices(mat_names, weights=mat_weights, k=1)[0]

            rfid_ok = 1
            if wb_seq == 117:
                rfid_ok = 0
                add_alarm(ts, "WEIGHBRIDGE", "CRITICAL", "UNVERIFIED_RFID", f"Unregistered RFID at gate for {trk_id}", 0.0)

            tare = round(nom_tare + rng.uniform(-0.15, 0.15), 2)
            if wb_seq in (64, 212):
                tare = round(nom_tare + 0.65, 2)
                add_alarm(ts, "WEIGHBRIDGE", "WARNING", "TARE_DRIFT", f"Tare drift > 0.40t on {trk_id}", tare - nom_tare)

            net = round(rng.uniform(18.5, 26.8), 2)
            if wb_seq in (95, 241):
                net = round(rng.uniform(28.6, 30.4), 2)
                add_alarm(ts, "WEIGHBRIDGE", "CRITICAL", "OVERLOAD", f"Net payload > 28.0t on {trk_id}", net)

            gross = round(tare + net, 2)
            wb_rows.append((f"WB_{wb_seq:04d}", ts, shift_date, trk_id, plate, drv_id, rfid_ok, mat, tare, gross, net))
            wb_seq += 1

        # 3. RFID Fuel dispensing (8/day = 56/week)
        for _ in range(8):
            trk_id, _, _, _ = rng.choice(TRUCKS)
            _, drv_rfid = rng.choice(DRIVERS)
            f_dt = day_start + timedelta(minutes=rng.randint(20, ACTIVE_HOURS_PER_DAY * 60 - 20))
            ts = f_dt.isoformat()

            rfid_ok = 1
            if fuel_seq == 29:
                rfid_ok = 0
                drv_rfid = "RFID_UNKNOWN"
                add_alarm(ts, "FUEL_RFID", "CRITICAL", "UNVERIFIED_FUEL_RFID", f"Unauthorized fuel attempt on {trk_id}", 0.0)

            liters = round(rng.uniform(75.0, 145.0), 2)
            if fuel_seq in (14, 47):
                liters = round(rng.uniform(188.0, 215.0), 2)
                add_alarm(ts, "FUEL_RFID", "WARNING", "FUEL_SPIKE", f"Dispense > 180L on {trk_id}", liters)

            fuel_rows.append((f"FUEL_{fuel_seq:04d}", ts, shift_date, trk_id, drv_rfid, rfid_ok, liters))
            fuel_seq += 1

    conn.executemany("INSERT INTO weighbridge_events VALUES (?,?,?,?,?,?,?,?,?,?,?)", wb_rows)
    conn.executemany("INSERT INTO conveyor_telemetry VALUES (?,?,?,?,?,?,?)", conv_rows)
    conn.executemany("INSERT INTO fuel_dispense VALUES (?,?,?,?,?,?,?)", fuel_rows)
    conn.executemany("INSERT INTO energy_pac3200 VALUES (?,?,?,?,?,?,?)", energy_rows)
    conn.executemany("INSERT INTO anomalies VALUES (?,?,?,?,?,?,?)", alarm_rows)
    conn.commit()
    conn.close()

    print(
        f"Simulated 1 production week (2026-11-16 to 2026-11-22) -> {db_path.name}: "
        f"weighbridge={len(wb_rows)}, conveyor={len(conv_rows)}, "
        f"fuel={len(fuel_rows)}, energy={len(energy_rows)}, anomalies={len(alarm_rows)}."
    )


if __name__ == "__main__":
    main()
