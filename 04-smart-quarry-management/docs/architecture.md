# System Architecture: Smart Quarry Management (TAIMET Heritage -> Modern Digital Twin)

**Origin:** Based on Yassine Albouchi's 2019–2020 Mechatronics Engineering final project at **TAIMET Industry** (Industrial Supervision & Production Digitization).  
**Prototype Engine:** Python 3 Standard Library + SQLite 3 (`app/quarry.db`) + Self-Contained SCADA Web UI (`app/index.html`)

---

## 1. Original 2019–2020 TAIMET Architecture vs. Modern Prototype

| Layer | Original TAIMET Industry Stack (2019–2020) | Modern Digital-Twin Prototype (2026) |
| :--- | :--- | :--- |
| **Field & PLC / Sensors** | Weighbridge load cells, RFID/Bluetooth truck & driver readers, Conveyor mass-flow belt scale (T/H), RFID fuel dispenser, Siemens PAC3200 power analyzer (Modbus TCP/RTU) | Deterministic 1-week digital twin (`app/simulate.py`, `seed=42`) generating synchronized 15-min & event-level telemetry |
| **Supervision & Ingestion** | NI LabVIEW real-time acquisition & HMI | Python 3 stdlib ingestion & deterministic anomaly rules engine |
| **Database** | Microsoft SQL Server (relational production & alarm tables) | SQLite 3 (`app/quarry.db`) with normalized tables (`weighbridge_events`, `conveyor_telemetry`, `fuel_dispense`, `energy_pac3200`, `anomalies`) |
| **Visualization & Remote Access** | LabVIEW Web Publishing / Remote Desktop HMI | Standalone dark-theme SCADA HTML5 dashboard (`app/index.html`) + SVG capture (`screenshots/dashboard.svg`) |

---

## 2. Core Telemetry Modules & Anomaly Rules

1. **Weighbridge & RFID/Bluetooth Gate (`weighbridge_events`):**
   - Captures `truck_id`, `driver_rfid`, `tare_tonnes`, `gross_tonnes`, `net_tonnes`, `material_grade`.
   - **Anomalies:** `OVERLOAD` (`net_tonnes > 28.0 t`), `TARE_DRIFT` (`|tare_tonnes - nominal_tare| > 0.40 t`), `UNVERIFIED_RFID` (missing/unregistered tag).
2. **Conveyor Mass Flow (`conveyor_telemetry`):**
   - 15-minute intervals measuring `throughput_tph` (tonnes/hour), `belt_status` (`RUNNING`, `IDLE`, `FAULT_JAM`), and `crusher_load_pct`.
   - **Anomalies:** `CONVEYOR_JAM` (`belt_status = 'FAULT_JAM'`), `LOW_THROUGHPUT` (`RUNNING` with `< 110 T/H`).
3. **RFID Fuel Management (`fuel_dispense`):**
   - Logs `equipment_id`, `operator_rfid`, `liters`, and `fuel_rate_l_per_t`.
   - **Anomalies:** `UNVERIFIED_FUEL_RFID`, `FUEL_SPIKE` (`liters > 180 L` single dispense).
4. **Energy Supervision — Siemens PAC3200 Modbus (`energy_pac3200`):**
   - 15-minute intervals measuring `active_power_kw`, `kwh_interval`, `power_factor`, and `voltage_l1_v`.
   - **Anomalies:** `LOW_POWER_FACTOR` (`power_factor < 0.85` — reactive energy penalty risk), `PEAK_DEMAND_SPIKE` (`active_power_kw > 420 kW`).
