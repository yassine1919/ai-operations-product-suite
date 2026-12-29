# Business & Product Requirements Document (BRD / PRD): Credit Risk AI

**Document ID:** PRD-CREDIT-RISK-001  
**Regulatory Scope:** EU AI Act (Regulation (EU) 2024/1689 — Annex III High-Risk) & GDPR Art. 22  

---

## 1. Business Problem & Objectives

Digital lending workflows require fast, consistent Probability of Default (PD) estimation without sacrificing portfolio credit quality or regulatory explainability.

### Quantified KPI Targets (Hypotheses)
> **Note:** All target improvements below are **product hypotheses** pending live A/B pilot validation.

| KPI | Manual / Rule Baseline (Hypothesis) | Target (Post-Launch Hypothesis) | Guardrail |
| :--- | :--- | :--- | :--- |
| **Test ROC-AUC** | 0.500 (naive) / ~0.68 (static rules) | **>= 0.78** | Must beat naive baseline & stay calibrated |
| **Time-to-Decision (Auto-Approve)** | 24–48 hours manual review | **< 2 seconds** | Only for `PD < 0.15` band |
| **Manual Underwriting Queue Reduction** | 100% manual review | **-55% to -65% volume** | Mid-band (`0.15–0.25`) routed to HITL |
| **Approved Portfolio Default Rate** | ~9.5%–11.0% | **<= 5.0%** | Tracked monthly by vintage |
| **Max Segment Approval Gap** | Unmeasured | **<= 10.0%** | Audited post-hoc across `segment_code` |

---

## 2. User Stories & MoSCoW Prioritization

| ID | MoSCoW | User Story | Acceptance Criteria Summary |
| :--- | :--- | :--- | :--- |
| **US-01** | **Must Have** | As a **Credit Underwriter**, I want every PD score paired with the top-2 adverse reason codes, so that I can validate or override the recommendation in under 60 seconds. | Top-2 positive log-odds contributors rendered in plain language alongside PD score. |
| **US-02** | **Must Have** | As a **Risk Officer**, I want train-only standardization and strict exclusion of protected attributes, so that there is zero target leakage or direct discrimination. | `segment_code` excluded from feature matrix; means/stds computed on 70% train split only. |
| **US-03** | **Must Have** | As a **Compliance Lead**, I want every override logged with underwriter ID, timestamp, and justification code, so that we satisfy EU AI Act Art. 12 & 14. | Mandatory `override_reason` field whenever human decision differs from model tier. |
| **US-04** | **Should Have** | As a **Product Manager**, I want score-band calibration and expected-loss trade-off tables, so that Risk & Finance can align on PD cutoffs. | Calibration table across 5 PD bands + net portfolio value across 6 cutoffs. |
| **US-05** | **Could Have** | As a **Model Risk Auditor**, I want automated PSI/drift alerts on monthly vintages, so that calibration decay is caught before defaults spike. | Monthly PSI > 0.20 triggers model recalibration review. |

---

## 3. Decision Policy (3-Tier Routing)

| PD Score Band | Automated Action | Human-in-the-Loop Requirement |
| :--- | :--- | :--- |
| **`PD < 0.15`** | **Auto-Approve** (subject to hard fraud/KYC rules) | Post-hoc random 5% QA sampling |
| **`0.15 <= PD <= 0.25`** | **Refer to Underwriter** (Grey Zone) | Mandatory human review using top reason codes |
| **`PD > 0.25`** | **Recommend Decline** | Applicant notified with adverse reason codes & right to human review (GDPR Art. 22) |

*(Binary evaluation cutoff `0.18` is used in `app/evaluate.py` to benchmark precision, recall, and expected-loss trade-offs.)*

---

## 4. Assumptions, Risks & UAT Plan

- **Key Assumptions:** Synthetic applicants mirror clean bureau/income feeds; LGD is hypothesized at `60%` and net interest margin at `8%` for threshold modeling.
- **Risks & Mitigations:**
  - *Macroeconomic shift invalidates PD calibration* -> Quarterly recalibration + monthly PSI monitoring.
  - *Proxy bias via correlated features (e.g., income/tenure)* -> Post-hoc fairness slicing across `segment_code` + human override channel.
- **UAT Plan:** 2-week shadow-mode pilot alongside human underwriters (`n = 300` applications) verifying < 2s scoring, 100% reason-code completeness, and >= 90% underwriter agreement before enabling Auto-Approve.
