# 04 — Smart Quarry Management (TAIMET Digital Twin)

**Origin:** Modern Python + SQLite + SCADA digital-twin re-implementation of **Yassine Albouchi's 2019–2020 Mechatronics Engineering final project at TAIMET Industry** (Industrial Production Supervision for Quarries).  
**Stack:** Python 3 (Standard Library Only) + SQLite 3 + Dark-Theme SCADA HTML5/SVG  
**New to the system?** Read the plain-English walkthrough in [System Explained](./docs/system-explained.md) and view the [System Overview Diagram](./diagrams/system-overview.mmd).

> **At a Glance:** Smart Quarry Management connects five critical quarry operations—truck weighbridge gates with RFID verification, conveyor belt crushing throughput, RFID-controlled diesel fueling, Siemens electrical power monitoring, and a central alarm dashboard—into a single automated system. Instead of relying on paper tickets and end-of-month spreadsheets, plant managers can see in real time how many tonnes were crushed and shipped, how much electricity and fuel each tonne consumed, and which equipment anomalies require immediate action.

![Smart Quarry SCADA Dashboard](./screenshots/dashboard.svg)

---

## 1. Origin Story & Problem Statement

During 2019–2020 at **TAIMET Industry**, Yassine engineered an end-to-end quarry supervision system integrating **weighbridge load cells**, **RFID/Bluetooth truck & driver identification**, **conveyor belt mass flow (T/H)**, **RFID fuel dispensing**, and **Siemens PAC3200 Modbus energy analyzers** into **NI LabVIEW + SQL Server** with remote web access.

This portfolio project modernizes that real industrial architecture into a portable, zero-dependency **1-week digital-twin prototype** addressing four core quarry operational leaks:
- **Unverified Dispatch & Material Leakage:** Weighbridge tare drift, truck overloads (`> 28.0 t`), and unverified RFID gate entries.
- **Unplanned Conveyor Downtime:** Belt jams (`FAULT_JAM`) and low-throughput crusher runs (`< 110 T/H`).
- **Energy Cost & Power Factor Penalties:** Siemens PAC3200 monitoring of `kWh/tonne`, peak demand (`> 420 kW`), and reactive power factor (`PF < 0.85`).
- **Fuel Shrinkage:** Unmatched RFID fuel dispenses and abnormal consumption spikes (`> 180 L`).

---

## 2. Simulated Weekly KPIs (`2026-11-16` to `2026-11-22`, `seed=42`)

| Metric | Observed Value |
| :--- | :--- |
| **Dispatched Tonnage (Weighbridge)** | **6,352.04 t** (`280` truck gates) |
| **Conveyor Crushed Output & Uptime** | **18,525.07 t** (`92.19%` uptime, avg `179.4 T/H`) |
| **Energy Intensity (Siemens PAC3200)** | **1.88 kWh/t** (`34,895.97 kWh`, Avg PF `0.923`, Peak `462.0 kW`) |
| **Fuel Intensity (RFID Diesel)** | **0.98 L/t** (`6,247.82 L` across `56` dispenses) |
| **SCADA Anomalies Flagged** | **35 alarms** (`21` CRITICAL, `14` WARNING) |

---

## 3. How to Run (Python 3.9+ Stdlib Only)

From `04-smart-quarry-management/`:

```powershell
python app/simulate.py
python app/report.py
```

Open `app/index.html` in any browser to inspect the interactive dark-theme SCADA dashboard.

---

## 4. Artifact Navigation

| Artifact | Purpose | Link |
| :--- | :--- | :--- |
| **System Explained** | Plain-English guide to the 5 modules, data flow, KPIs, and TAIMET vs. prototype. | [docs/system-explained.md](./docs/system-explained.md) |
| **System Overview Diagram** | At-a-glance Mermaid flowchart of all 5 modules and outputs. | [diagrams/system-overview.mmd](./diagrams/system-overview.mmd) |
| **System Architecture** | Original TAIMET LabVIEW/SQL Server stack vs. modern SQLite/SCADA prototype. | [docs/architecture.md](./docs/architecture.md) |
| **Architecture Diagram** | Mermaid `graph TD` from field sensors/Modbus to SCADA alarms & HMI. | [diagrams/architecture.mmd](./diagrams/architecture.mmd) |
| **Business Case** | Quarry B2B market, leakage/energy/downtime value, pricing & ROI hypotheses. | [docs/business-case.md](./docs/business-case.md) |
| **Digital-Twin Simulator** | 1-week synthetic generator (`seed=42`) populating SQLite `app/quarry.db`. | [app/simulate.py](./app/simulate.py) |
| **SCADA Report & UI** | Console KPIs, dark-theme `app/index.html`, and `screenshots/dashboard.svg`. | [app/report.py](./app/report.py) |
| **Run Evidence** | Exact commands, row counts, real KPI outputs, and honest limitations. | [app/RUN_EVIDENCE.md](./app/RUN_EVIDENCE.md) |
| **Dashboard Capture** | Static SVG capture of the weekly SCADA telemetry dashboard. | [screenshots/dashboard.svg](./screenshots/dashboard.svg) |
