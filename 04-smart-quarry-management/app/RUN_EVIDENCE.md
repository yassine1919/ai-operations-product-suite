# Run Evidence: Smart Quarry Management Digital Twin

**Simulated Period:** `2026-11-16` to `2026-11-22` (7 days, 16 active hours/day `06:00–22:00` UTC)  
**Seed:** `42` (deterministic) | **Runtime:** Python 3.9.7 (standard library only, SQLite 3)

---

## 1. Exact Commands Executed

Executed from `04-smart-quarry-management/`:

```powershell
python app/simulate.py
python app/report.py
```

Both commands exited with code `0` on Windows.

---

## 2. Database Row Counts (`app/quarry.db`)

| Table | Row Count | Notes |
| :--- | :--- | :--- |
| `weighbridge_events` | **280** | 40 gates/day across `TRK_001`–`TRK_008` (`QR-01-SYN`–`QR-08-SYN`) |
| `conveyor_telemetry` | **448** | 15-min intervals (`7 days x 16h x 4`) |
| `fuel_dispense` | **56** | 8 RFID diesel dispenses/day |
| `energy_pac3200` | **448** | 15-min Siemens PAC3200 Modbus intervals |
| `anomalies` | **35** | `21` CRITICAL, `14` WARNING across all 4 modules |

---

## 3. Observed Console KPI Output

```text
=== SMART QUARRY MANAGEMENT — WEEKLY SCADA KPI REPORT ===
Dispatched Tonnage       : 6,352.04 t (280 trucks)
Conveyor Crushed Output  : 18,525.07 t (Uptime: 92.19%, Avg: 179.4 T/H)
Energy (Siemens PAC3200) : 34,895.97 kWh (1.88 kWh/t, Avg PF: 0.923, Peak: 462.0 kW)
Fuel (RFID Diesel)       : 6,247.82 L (0.98 L/t)
SCADA Anomalies Flagged  : 35 (21 CRITICAL, 14 WARNING)
```

---

## 4. Honest Limitations

1. **Simulated Telemetry:** All sensor values are synthetically generated (`seed=42`) rather than streamed from live physical Modbus TCP / RS-232 serial ports.
2. **Stockpile Buffer:** Conveyor crushed output (`18,525.07 t`) exceeds weekly weighbridge dispatch (`6,352.04 t`) by design, reflecting intermediate aggregate stockpile accumulation prior to customer haulage.
3. **Remaining Errors:** None (`0` errors on execution).
