# Run Evidence: TVDE FleetFlow Working Prototype

**Synthetic Period:** `2026-11-02` to `2026-11-29` (4 full Monday–Sunday ISO weeks: `2026-W45` to `2026-W48`)  
**Seed:** `42` (deterministic) | **Runtime:** Python 3.9.7 (standard library only, SQLite 3)

---

## 1. Exact Commands Executed

Executed from `02-data-product-tvde-fleetflow/`:

```powershell
python app/generate_data.py
python app/pipeline.py
python app/report.py
```

All three commands exited with code `0` on Windows.

---

## 2. Database Row Counts (`app/fleetflow.db`)

| Table | Row Count | Notes |
| :--- | :--- | :--- |
| `drivers` | **15** | `driver_001`–`driver_010` (60/40 commission split); `driver_011`–`driver_015` (EUR 245/week fixed lease) |
| `vehicles` | **12** | `vehicle_001`–`vehicle_012` (`AA-01-SYN`–`AA-12-SYN`, Hybrid / EV / Diesel) |
| `trips` | **1,680** | 60 trips/day x 28 days across Uber (55%) & Bolt (45%) in 6 Lisbon zones |
| `expenses` | **645** | Prio fuel/charging, Via Verde in-trip & deadhead tolls, Auchan wash/maintenance |
| `settlements` | **60** | 15 drivers x 4 ISO weeks (`2` discrepancies > EUR 0.05 flagged) |

---

## 3. Observed Monthly KPI Results

```text
=== TVDE FLEETFLOW — MONTHLY KPI REPORT (2026-11-02 to 2026-11-29) ===
Total Trips              : 1680
Gross Fare               : EUR 32217.53
Platform Fees            : EUR 8054.36
Net Fleet Revenue        : EUR 25830.45
Avg Trip Fare            : EUR 19.18
Avg Hourly Earnings      : EUR 34.10/hr
Total Fuel (Prio)        : EUR 5032.62
Total Tolls (Via Verde)  : EUR 1010.60 (Deadhead: EUR 170.66)
Maintenance / Wash       : EUR 912.20
Driver Net Payouts       : EUR 10283.30
Operator Net Margin      : EUR 9431.67 (36.51%)
Discrepancies (>EUR 0.05): 2
Dashboard written to C:\Users\Admin\Desktop\D1-Iskander\tp-data-ai-portfolio\02-data-product-tvde-fleetflow\app\index.html
```

---

## 4. Issues Found & Fixed During Execution

1. **Shared-vehicle expense double-counting:** Because 15 drivers share 12 vehicles, joining `expenses` solely on `assigned_vehicle_id` initially double-counted fuel and in-trip tolls. Fixed in `app/pipeline.py` by attributing in-trip tolls directly to the matching trip's `driver_id` and prorating shared vehicle expenses by weekly `trip_share`.
2. **Overlapping trip windows:** Initial random trip timestamps allowed two trips on the same vehicle to overlap, causing one toll to match two trips. Fixed in `app/generate_data.py` by advancing a per-vehicle sequential time cursor so trips on the same vehicle never overlap.
3. **Remaining errors:** None (`0` errors on final run; only the 2 intentionally injected synthetic anomalies were flagged).
