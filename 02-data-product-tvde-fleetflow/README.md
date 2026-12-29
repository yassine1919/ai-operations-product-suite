# 02 — TVDE FleetFlow: Multi-Source Fleet Reconciliation & Margin Data Product

**Role Alignment:** Data Product Developer  
**Domain:** Portuguese TVDE Fleet Operations (Lisbon Metropolitan Area)  
**Architecture:** PostgreSQL Medallion (Bronze / Silver / Gold Star Schema) + Power BI (DAX) + SQL Data Quality Contracts  

---

## 1. Business Context & Problem Statement

Operating a TVDE (Transporte Individual e Remunerado de Passageiros em Veículos Descaracterizados) fleet in Lisbon requires reconciling **five asynchronous, heterogeneous data feeds** every week:
1. **Uber Driver / Fleet Portal** (trip payouts, platform fees, tips, toll reimbursements)
2. **Bolt Fleet Portal** (trip payouts, bonuses, cash/card adjustments, platform fees)
3. **Prio Energy Fleet Cards** (fuel & EV charging transactions with 23% IVA)
4. **Via Verde** (highway/bridge toll passages — distinguishing passenger-reimbursed in-trip tolls vs. deadhead fleet costs)
5. **Auchan / Fleet Maintenance & Expenses** (ad-hoc fuel, car wash, and minor operational receipts)

Manual spreadsheet reconciliation across these CSV/API exports takes **6–8 hours per week**, delays driver payout visibility, and leaves margin leaks (unmatched tolls, duplicate trip exports, or commission-split errors) undetected until month-end.

---

## 2. Quantified Product Targets

| Metric | Baseline (Manual Excel) | Target (TVDE FleetFlow) | Impact |
| :--- | :--- | :--- | :--- |
| **Ingestion Pipeline Success Rate** | ~91% (manual format errors) | **>= 99.8%** | Automated schema validation & quarantine |
| **Weekly Batch Reconciliation Runtime** | 6–8 hours manual work | **< 45 seconds** | End-to-end SQL Medallion pipeline |
| **Manual Reconciliation Hours Saved** | 0 hrs | **7.5 hrs / week** (~390 hrs/year) | Eliminates manual VLOOKUPs & CSV merging |
| **Driver Payout Dispute Rate** | 8.5% of weekly settlements | **< 1.5% (-82% rel.)** | Transparent line-item breakdown & < EUR 0.05 tolerance |
| **Fleet Margin Visibility Lag** | 7–10 days post-week close | **< 24 hours** | Daily incremental Gold refresh |

---

## 3. Portuguese TVDE Operational & Fiscal Context

- **Weekly Settlement Cycle:** Monday `00:00` to Sunday `23:59` (`Europe/Lisbon`), closed and audited every Tuesday.
- **Commission & Lease Models:** Supports both percentage commission splits (e.g., `60/40` or `55/45` net payout split after platform fee) and fixed weekly vehicle lease (`EUR 220–280/week`) + operator management fee.
- **IVA / VAT Treatment:**
  - **TVDE Passenger Transport:** Subject to **6% IVA** (reduced rate in Portugal).
  - **Fuel (Prio / Auchan) & Tolls (Via Verde):** Charged at **23% IVA** (diesel partial deductibility / EV 100% deductibility under Portuguese CIVA Art. 21).
  - **Platform Fees (Uber B.V. / Bolt Operations OÜ):** Intra-EU B2B reverse-charge (*autoliquidação*).
- **Via Verde Pass-Through vs. Fleet Cost:** Tolls matched to an active Uber/Bolt trip timestamp are treated as passenger/platform pass-throughs; unmatched deadhead tolls are allocated to fleet/driver cost per contract rules.

---

## 4. Execution Order (PostgreSQL)

Run the SQL scripts in the following order on any PostgreSQL 13+ instance:
1. `sql/01_bronze_ingestion_schema.sql` — Create Bronze raw landing tables.
2. `sql/03_gold_star_schema_ddl.sql` — Create Gold dimensions and fact tables.
3. `sql/00_synthetic_seed_sample.sql` — Load synthetic seed data (drivers, vehicles, dates, expense categories, and raw Bronze feeds).
4. `sql/02_silver_cleansing_transforms.sql` — Cleanse, deduplicate, hash driver IDs, validate Lisbon geo-bounds, and load Silver tables.
5. `sql/04_reconciliation_logic.sql` — Populate Gold fact tables and run weekly settlement reconciliation with discrepancy flagging (`> EUR 0.05`).
6. `sql/05_data_quality_contracts.sql` — Execute automated SQL data quality assertions.

---

## 5. Artifact Navigation

| Artifact | Purpose | Link |
| :--- | :--- | :--- |
| **Data Architecture Spec** | Source contracts, Medallion design, SCD Type 2, late-arriving data, idempotency, GDPR & PII. | [docs/data-architecture.md](./docs/data-architecture.md) |
| **Medallion Diagram** | Mermaid flowchart from 5 raw feeds through Bronze/Silver/Gold to Power BI. | [diagrams/medallion-architecture.mmd](./diagrams/medallion-architecture.mmd) |
| **Synthetic Seed Script** | End-to-end synthetic Portuguese TVDE dataset (no real names, plates, or IBANs). | [sql/00_synthetic_seed_sample.sql](./sql/00_synthetic_seed_sample.sql) |
| **Bronze Ingestion DDL** | Raw landing tables with `ingestion_timestamp`, `source_file_name`, `batch_id`. | [sql/01_bronze_ingestion_schema.sql](./sql/01_bronze_ingestion_schema.sql) |
| **Silver Cleansing SQL** | ISO timestamps, EUR normalization, SHA-256 driver hashing, Lisbon bounding box, `ROW_NUMBER()` dedup. | [sql/02_silver_cleansing_transforms.sql](./sql/02_silver_cleansing_transforms.sql) |
| **Gold Star Schema DDL** | `dim_driver`, `dim_vehicle`, `dim_date`, `dim_expense_category`, `fact_trips`, `fact_expenses`, `fact_daily_driver_reconciliation`. | [sql/03_gold_star_schema_ddl.sql](./sql/03_gold_star_schema_ddl.sql) |
| **Reconciliation Logic** | Settlement math, Via Verde pass-through matching, discrepancy flagging (`> EUR 0.05`) & reason codes. | [sql/04_reconciliation_logic.sql](./sql/04_reconciliation_logic.sql) |
| **Data Quality Contracts** | Executable SQL assertions for nulls, positive amounts, referential integrity, and `< 24h` freshness SLA. | [sql/05_data_quality_contracts.sql](./sql/05_data_quality_contracts.sql) |
| **Power BI & DAX Measures** | Semantic model DAX measures for revenue, costs, utilization, margin %, and reconciliation health. | [docs/powerbi-dax-measures.md](./docs/powerbi-dax-measures.md) |
| **Working Prototype (`app/`)** | Runnable Python stdlib + SQLite ELT pipeline, synthetic generator, HTML dashboard, and run evidence. | [app/RUN_EVIDENCE.md](./app/RUN_EVIDENCE.md) |
| **Business Case** | Portuguese TVDE market sizing, target segments, SaaS pricing tiers, ROI hypotheses, GTM & risks. | [docs/business-case.md](./docs/business-case.md) |

## Dashboard

![FleetFlow dashboard](screenshots/dashboard.png)
