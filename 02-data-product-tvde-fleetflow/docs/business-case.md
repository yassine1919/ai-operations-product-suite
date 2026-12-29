# Business Case: TVDE FleetFlow (Portugal)

> **Note:** All market sizing, pricing, conversion, and ROI figures below are **hypotheses** for product discovery and commercial validation—not audited historical actuals.

---

## 1. Portuguese TVDE Market Context

Portugal's regulated TVDE sector (Law 45/2018) operates primarily across **Lisbon (AML)** and **Porto (AMP)**, with thousands of licensed small-to-medium fleet operators (*operadores TVDE*) managing 5 to 80+ vehicles across Uber and Bolt.

### Structural Pain Points for Fleet Operators
- **Fragmented Weekly Settlement:** Operators must reconcile Uber, Bolt, Prio/Galp fuel cards, Via Verde tolls, and maintenance receipts every Monday–Tuesday before paying drivers.
- **Hidden Margin Leaks:** Unmatched deadhead Via Verde tolls, duplicate CSV exports, and miscalculated commission-split vs. fixed-lease deductions silently erode 2–5% of net fleet margin.
- **Driver Trust & Churn:** Delayed or opaque settlement sheets drive weekly payout disputes and high driver turnover.

---

## 2. Target Client Segments

| Segment | Fleet Size | Profile | Primary Buying Trigger |
| :--- | :--- | :--- | :--- |
| **Tier A: Emerging Fleets** | 5–15 vehicles | Owner-operator managing Excel manually on weekends | Save 6–8 hours/week; eliminate payout calculation errors |
| **Tier B: Growth Fleets (ICP)** | 16–50 vehicles | Dedicated fleet manager; mix of commission-split and fixed-lease drivers | Real-time vehicle P&L, Via Verde pass-through auditing, < 24h margin visibility |
| **Tier C: Enterprise Operators** | 50+ vehicles | Multi-city operations, in-house accounting & HR | API/ERP export, automated IVA/VAT categorization (6% vs. 23%), SLA monitoring |

---

## 3. Proposed Pricing Tiers (SaaS Hypotheses)

| Tier | Target Segment | Monthly Price (Excl. IVA) | Included Capabilities |
| :--- | :--- | :--- | :--- |
| **Starter** | Up to 12 vehicles | **EUR 79 / month** | Automated CSV ingestion (Uber, Bolt, Prio, Via Verde), weekly settlement PDF/HTML |
| **Pro (Core)** | Up to 35 vehicles | **EUR 179 / month** | Everything in Starter + discrepancy flagging (`> EUR 0.05`), toll trip-matching, Power BI/dashboard views |
| **Scale** | 36–100 vehicles | **EUR 349 / month** | Multi-fleet consolidation, custom commission/lease rules, accountant IVA export, priority support |

---

## 4. Unit Economics & Customer ROI (Hypotheses)

### Customer ROI Hypothesis (25-Vehicle Pro Fleet)
- **Manual Labor Saved:** ~7.5 hours/week x 4.33 weeks = **32.5 hours/month** saved (valued at ~EUR 15/hr = **EUR 487/month**).
- **Margin Leakage Recovered:** Detecting unmatched tolls and platform payout variances recovers an estimated **EUR 180–350/month** across 25 vehicles.
- **Total Monthly Value:** **EUR 667–837/month** vs. **EUR 179/month** subscription (**~3.7x–4.7x ROI hypothesis**).

### SaaS Unit Economics Hypotheses
- **Estimated CAC (Direct Lisbon Outreach + Referrals):** EUR 250 per fleet.
- **Gross Margin Hypothesis:** ~85% (lightweight SQL/Python batch compute; zero per-seat LLM costs).
- **Payback Period Hypothesis:** < 2 months on Pro tier.

---

## 5. Go-To-Market (GTM) Phases

1. **Phase 1 — Design Partner Pilot (Months 1–2):** Onboard 3–5 Lisbon fleets (free 60-day pilot) to validate CSV edge cases (Uber/Bolt format changes, Via Verde OBU swaps) and refine discrepancy rules.
2. **Phase 2 — Commercial Launch in AML (Months 3–5):** Convert pilots to paid Pro tier; target 20 paying fleets in Lisbon via direct operator referrals and TVDE accounting partnerships.
3. **Phase 3 — Porto Expansion & Accounting Integrations (Months 6+):** Add automated *e-fatura* / TOC accounting exports (Moloni / PHC / Sage) and expand to Porto operators.

---

## 6. Key Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Uber/Bolt change CSV schemas without notice** | Broken weekly ingestion | Schema validation + quarantine table + rapid parser hotfix SLA (< 24h) |
| **Low willingness-to-pay among micro-fleets (< 5 cars)** | High churn / low LTV | Focus GTM on 15–50 vehicle Growth Fleets where manual Excel breaks down |
| **Data privacy / GDPR concerns over driver earnings** | Blocked sales | Pseudonymized analytics (`driver_id` / SHA-256), EU-hosted storage, zero passenger PII ingested |
