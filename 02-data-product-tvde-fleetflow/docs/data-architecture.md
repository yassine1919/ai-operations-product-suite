# Data Architecture Specification: TVDE FleetFlow

**Platform:** PostgreSQL 13+ (Medallion Warehouse) -> Power BI Semantic Model  
**Timezone:** `Europe/Lisbon` (UTC+0 / UTC+1 DST) | **Currency:** `EUR`  

---

## 1. Source Systems & Data Contracts

| Feed | Ingestion Cadence | Format | Primary Key / Natural Key | Key Fiscal & Operational Fields |
| :--- | :--- | :--- | :--- | :--- |
| **Uber Fleet** | Daily / Weekly | CSV / REST | `trip_uuid` | `gross_fare`, `platform_fee`, `toll_reimbursement`, `tip`, `net_payout`, `pickup_lat/lon` |
| **Bolt Fleet** | Daily / Weekly | CSV / REST | `order_id` | `ride_price`, `bolt_commission`, `cash_collected`, `net_earnings`, `pickup_lat/lon` |
| **Prio Energy** | Daily | CSV | `transaction_id` | `card_number_masked`, `vehicle_plate`, `fuel_type`, `liters`, `gross_amount`, `iva_rate (23%)` |
| **Via Verde** | Daily | CSV / XML | `passage_id` | `obu_id`, `vehicle_plate`, `entry_plaza`, `exit_plaza`, `passage_timestamp`, `amount_eur` |
| **Auchan / Fleet** | Weekly | CSV | `receipt_id` | `expense_category`, `vehicle_plate`, `merchant_name`, `gross_amount`, `iva_rate` |

### Contract Enforcement
- Every Bronze table stores raw string/text payloads alongside three mandatory audit columns:
  - `ingestion_timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()`
  - `source_file_name TEXT NOT NULL`
  - `batch_id UUID NOT NULL`
- Malformed rows (missing natural key, unparseable date/currency) are routed to `silver_quarantine_records` rather than failing the entire batch, preserving **>= 99.8% ingestion availability**.

---

## 2. Medallion Architecture Design Decisions

### Bronze Layer (Raw Immutable Landing)
- **Append-Only:** Never updated or deleted during normal runs; preserves exact source formatting (e.g., European comma decimals `'18,45'`, local timestamps without offsets) for full auditability and replay.

### Silver Layer (Cleansed, Conformed & Privacy-Safe)
- **Timestamp Standardization:** All local `Europe/Lisbon` strings are parsed and cast to UTC `TIMESTAMPTZ`.
- **EUR Normalization:** Strips currency symbols (`EUR`, `€`), converts comma decimals to dots, and casts to `NUMERIC(10, 2)`.
- **PII Hashing:** Raw driver identifiers (license numbers / platform UUIDs) are hashed using **SHA-256** (`encode(sha256(...), 'hex')`) before entering Silver/Gold analytical tables.
- **Geospatial Validation:** Trips are validated against the **Lisbon Metropolitan Area bounding box** (`lat BETWEEN 38.40 AND 39.00`, `lon BETWEEN -9.50 AND -8.70`). Out-of-bounds coordinates are flagged `is_valid_geo = FALSE`.
- **Deduplication:** `ROW_NUMBER() OVER (PARTITION BY source_system, source_record_id ORDER BY ingestion_timestamp DESC) = 1` eliminates overlapping weekly export files.

### Gold Layer (Dimensional Star Schema)
- Optimized for Power BI DirectQuery/Import mode with integer surrogate keys (`driver_sk`, `vehicle_sk`, `date_sk`, `category_sk`), pre-aggregated `fact_daily_driver_reconciliation`, and explicit discrepancy reason codes.

---

## 3. Slowly Changing Dimensions (SCD Type 2)

Both `dim_driver` and `dim_vehicle` implement **SCD Type 2** tracking via `effective_from`, `effective_to`, and `is_current`:
- **Why:** If a driver switches from a `55/45` commission split to a `EUR 250/week` fixed lease mid-month, historical trips must retain the contract terms active on the trip date, while new trips use the updated terms.
- **Vehicle Assignment:** Tracks which `driver_sk` held a given `vehicle_sk` (`plate_code`) during each date range so Prio fuel and Via Verde tolls are attributed accurately.

---

## 4. Late-Arriving Data, Idempotency & Replay

- **Late-Arriving Tolls/Adjustments:** Via Verde passages and Uber/Bolt fare adjustments frequently arrive 24–72 hours after trip completion.
- **Idempotent Reprocessing:** Silver and Gold loads use **rolling 7-day window `MERGE` / `ON CONFLICT DO UPDATE`** keyed by natural keys (`source_system`, `source_record_id`) or composite grain (`date_sk`, `driver_sk`). Re-running any `batch_id` produces the exact same Gold state without duplicates.
- **Full Replay:** Because Bronze is append-only, Truncate-and-Reload of Silver/Gold from Bronze can reconstruct the entire warehouse deterministically.

---

## 5. GDPR Retention, Security & PII Handling

- **Data Minimization:** Passenger names, phone numbers, and exact drop-off addresses are **never ingested** into Bronze.
- **Pseudonymization:** Driver operational analytics use `driver_hash` (SHA-256) in Silver/Gold; real names and IBANs remain isolated in the encrypted HR/Payroll system outside the analytics warehouse.
- **Retention Policy:**
  - Bronze raw feeds: **90 days** rolling purge (unless flagged for tax audit).
  - Gold aggregated financial & tax records: **10 years** (aligned with Portuguese *Autoridade Tributária* statutory retention requirements for accounting records, strictly pseudonymized).
- **Access Control:** Role-based access (RBAC) separating Data Engineering (Bronze/Silver write) from BI/Finance (Gold read-only).
