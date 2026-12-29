# EU AI Act High-Risk Governance & Model Card: Credit Risk AI

**Regulatory Classification:** **High-Risk AI System** under **Regulation (EU) 2024/1689 (EU AI Act), Annex III, Section 5(b)** (*"AI systems intended to be used to evaluate the creditworthiness of natural persons or establish their credit score"*).

---

## 1. EU AI Act High-Risk Obligations Mapping

| Article | Obligation | Implementation in Credit Risk AI |
| :--- | :--- | :--- |
| **Art. 9 — Risk Management** | Continuous risk identification & mitigation | Pre-deployment calibration, expected-loss stress testing, and monthly PSI drift checks. |
| **Art. 10 — Data Governance** | Relevant, representative, error-free data | Synthetic schema validation, train-only scaling, exclusion of protected attributes from inference. |
| **Art. 11 — Technical Docs** | Up-to-date system & model documentation | Maintained via [brd-prd.md](./brd-prd.md), [architecture.md](./architecture.md), and Model Card below. |
| **Art. 12 — Record-Keeping** | Automatic, traceable event logging | Immutable audit log capturing inputs, `pd_score`, top reason codes, and human overrides. |
| **Art. 13 — Transparency** | Clear instructions & output interpretability | Exact linear log-odds reason codes (`w_j * z_j`) provided for every scored application. |
| **Art. 14 — Human Oversight** | Effective human-in-the-loop (HITL) control | Grey-zone (`0.15–0.25`) routed to underwriters; mandatory override & appeal path (GDPR Art. 22). |
| **Art. 15 — Accuracy & Robustness** | Consistent performance & security | Out-of-sample AUC/KS/Gini gates; L2 regularization preventing coefficient instability. |

---

## 2. Concise Model Card

- **Model Type:** L2-Regularized Logistic Regression (`logistic_regression_gd_l2`)
- **Intended Use:** Decision-support PD scoring for consumer loan applications in EU-regulated environments.
- **Out-of-Scope Use:** Automated unappealable rejections; employment, insurance, or biometric profiling.
- **Input Features (9):** Income, DTI, credit history, utilization, 12m late payments, tenure, employment stability, loan amount, loan term.
- **Excluded Attributes:** `applicant_id`, `segment_code` (fairness audit only).

---

## 3. Human-in-the-Loop Override & Audit Log Schema

Underwriters can override any model tier when verified context (e.g., documented salary increase or one-off medical expense) is not captured in bureau feeds.

### Mandatory Audit Log Fields
`event_id`, `timestamp_utc`, `applicant_id`, `model_version`, `pd_score`, `policy_tier`, `top_reason_codes`, `underwriter_id`, `final_decision`, `override_flag`, `override_reason_code`.

---

## 4. Fairness Method, Honest Limits & Drift Monitoring

- **Fairness Method:** Post-hoc slicing across `segment_code` (`A`, `B`, `C`) measuring **Approval Rate Parity** (Demographic Parity gap) and **Approved Default Rate** parity.
- **Honest Limits:**
  1. Synthetic `segment_code` is uncorrelated with default in the generator, so observed gaps reflect finite-sample variance (`n=600` test) rather than real-world structural disparities.
  2. Real deployments must audit proxy correlations (e.g., postal code or income proxies) and cannot rely solely on Demographic Parity when base rates differ across groups.
- **Monitoring & Drift Plan:**
  - **Weekly:** Track approval rate, average PD, and human override rate (`> 15%` triggers review).
  - **Monthly:** Compute Population Stability Index (`PSI`) on input features and `PD` distribution (`PSI > 0.20` triggers recalibration).
  - **Quarterly:** Vintage default back-testing (predicted PD vs. realized 90+ DPD) and fairness re-audit.
