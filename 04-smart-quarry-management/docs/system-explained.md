# System Explained: Smart Quarry Management

**Audience:** Operations leaders, recruiters, and non-specialists — how the quarry supervision system works end to end, why each module exists, and what the numbers prove.

---

## 1. The Quarry Problem (Why Paper & Disconnected Tools Fail)

An aggregate quarry extracts rock, crushes it into graded stone (limestone, granite, sand), and loads it onto customer trucks. Without automated supervision, four silent leaks erode profitability every shift:
- **Unbilled Material & Overload Risk:** Paper weighbridge tickets miss truck tare-weight drift, unverified gate entries, or overloaded axles (`> 28.0 t`).
- **Blind Conveyor Downtime:** When a primary crusher or conveyor belt jams, every idle minute stalls haulage without an immediate timestamped alarm.
- **Fuel Shrinkage:** Open diesel pumps cannot prove which machine or operator took fuel, leaving 3–6% consumption variance unexplained.
- **Hidden Energy Waste:** High-draw crushers running with poor electrical Power Factor (`PF < 0.85`) or exceeding peak kW limits trigger utility penalties and inflate cost per tonne.

---

## 2. The 5 Integrated Modules

| Module | What It Measures | Problem It Solves |
| :--- | :--- | :--- |
| **1. Weighbridge + RFID/Bluetooth Gate** | Truck tare, gross, net payload (`t`), material grade, and RFID/BT truck + driver identity. | Eliminates manual ticket tampering, catches overloads (`> 28.0 t`), and flags tare drift (`> 0.40 t`). |
| **2. Conveyor Mass Flow (T/H)** | Belt scale throughput (`tonnes/hour`), belt state (`RUNNING`/`IDLE`/`FAULT_JAM`), and crusher load (`%`). | Exposes unplanned stops immediately and quantifies true crushing uptime (`92.19%`). |
| **3. RFID Fuel Management** | Diesel liters dispensed per equipment ID and verified operator RFID tag. | Prevents unauthorized fueling (`UNVERIFIED_FUEL_RFID`) and flags abnormal spikes (`> 180 L`). |
| **4. Energy Supervision (Siemens PAC3200)** | Active power (`kW`), energy (`kWh`), Power Factor (`PF`), and line voltage via Modbus. | Tracks true `kWh/tonne` efficiency and catches `PF < 0.85` penalty risk or `> 420 kW` spikes. |
| **5. Central Supervision & Web HMI** | Aggregates all 4 field feeds into a unified database, alarm log, and remote SCADA dashboard. | Replaces end-of-month spreadsheets with live shift visibility for plant managers. |

---

## 3. End-to-End Data Flow

1. **Capture:** Field sensors (load cells, RFID readers, belt scale, fuel meter, PAC3200 analyzer) emit events and 15-minute telemetry.
2. **Validate & Flag:** The ingestion layer (`app/simulate.py`) checks every record against operational thresholds and writes any breach directly into the `anomalies` alarm log.
3. **Store:** Clean production records and alarms land in a structured relational database (`app/quarry.db`).
4. **Serve:** `app/report.py` computes shift/weekly KPIs and renders both the interactive SCADA web dashboard (`app/index.html`) and a static visual capture (`screenshots/dashboard.svg`).

*(See [diagrams/system-overview.mmd](../diagrams/system-overview.mmd) for the at-a-glance flow.)*

---

## 4. What Each KPI Proves (1-Week Simulated Evidence)

| KPI | Observed Result | What It Proves to Management |
| :--- | :--- | :--- |
| **Dispatched Tonnage** | **6,352.04 t** (`280` gates) | Every outgoing tonne is tied to a verified truck/driver RFID and weighed gross-minus-tare. |
| **Conveyor Output & Uptime** | **18,525.07 t** (`92.19%` uptime, `179.4 T/H`) | Proves crusher utilization and separates stockpile production from customer dispatch. |
| **Energy Intensity** | **1.88 kWh/t** (`34,895.97 kWh`, PF `0.923`) | Links electricity cost directly to crushed tonnage and confirms healthy average Power Factor. |
| **Fuel Intensity** | **0.98 L/t** (`6,247.82 L`) | Benchmarks diesel efficiency per dispatched tonne and isolates outlier dispenses. |
| **SCADA Anomalies Flagged** | **35 alarms** (`21` CRITICAL, `14` WARNING) | Demonstrates automated exception handling instead of manual log-hunting. |

---

## 5. Original TAIMET (2019–2020) vs. Modern Prototype

- **Original TAIMET Industry System (2019–2020):** Engineered by Yassine Albouchi using **NI LabVIEW** for real-time PLC/Modbus/RFID acquisition, **Microsoft SQL Server** for relational storage, and LabVIEW remote web access for plant supervision.
- **Modern Portfolio Prototype (2026):** Re-implements the exact same 5-module industrial logic using **zero-dependency Python 3**, **SQLite**, and a **dark-theme HTML5/SVG SCADA dashboard** so any reviewer or recruiter can run and inspect the complete system locally in seconds.
