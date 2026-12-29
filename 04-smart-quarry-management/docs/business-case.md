# Business Case: Smart Quarry Management (B2B Industrial IoT)

> **Note:** All market, pricing, savings, and ROI figures below are **hypotheses** for B2B productization—not audited customer financials.

---

## 1. Quarry & Aggregate Mining Pain Points

Mid-size aggregate quarries (300,000–1,000,000 tonnes/year) typically operate with disconnected paper weighbridge tickets, unmonitored diesel tanks, and reactive electrical billing:
1. **Material Leakage & Dispatch Errors:** Unverified truck tare weights or unlogged bypass trips cause an estimated **2–4% unbilled material leakage**.
2. **Energy Cost (`kWh/tonne`):** Running primary/secondary crushers during peak tariff windows or with degraded power factor (`PF < 0.85`) triggers utility reactive penalties and inflates cost per tonne.
3. **Unplanned Conveyor Downtime:** Belt jams and crusher stalls detected late cost **EUR 450–900/hour** in idle haulage and lost output.
4. **Fuel Shrinkage:** Non-RFID diesel dispensing leaves **3–6% fuel variance** untracked.

---

## 2. Target B2B Segments & Pricing Hypotheses

| Tier | Target Quarry Size | Monthly SaaS / Edge Fee (Hypothesis) | Included Modules |
| :--- | :--- | :--- | :--- |
| **Site Core** | Single-pit quarry (< 500k t/yr) | **EUR 490 / month** | Weighbridge + RFID truck/driver log + daily tonnage & anomaly report |
| **Full SCADA** | Multi-line quarry (500k–1.5M t/yr) | **EUR 990 / month** | Full Core + Conveyor T/H + Siemens PAC3200 `kWh/t` + RFID fuel control |
| **Multi-Site Group** | Regional aggregates group (3+ sites) | **EUR 2,400 / month** | Centralized multi-quarry benchmarking + ERP/invoicing export |

---

## 3. Customer ROI Hypothesis (Mid-Size Quarry, 600k Tonnes/Year)

- **Material Leakage Recovery (1.5% conservative):** ~9,000 t/yr x EUR 9/t = **EUR 81,000/yr** (or **EUR 6,750/month**).
- **Energy & Power-Factor Optimization:** Eliminating `PF < 0.85` penalties + peak-shaving crushers saves an estimated **EUR 1,200–2,000/month**.
- **Fuel Control (3% variance reduction):** ~18,000 L/month x 3% x EUR 1.55/L = **~EUR 837/month**.
- **Total Value Hypothesis:** **~EUR 8,787/month** vs. **EUR 990/month** Full SCADA fee (**~8.8x gross ROI hypothesis**).

---

## 4. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Harsh quarry dust/vibration disrupts RFID or load cells** | Missing weighbridge events | IP67 industrial readers + local edge buffer + `UNVERIFIED_RFID` alarm |
| **Legacy PLCs lack Ethernet/Modbus TCP** | Integration delay | RS-485 Modbus RTU-to-TCP gateway; phased module onboarding |
| **Operator resistance to RFID fuel/gate tracking** | Bypass attempts | Role-based shift supervisor sign-off + automated tare-drift alerts |
