# System Architecture & Data Dictionary: Credit Risk AI

**Pipeline Type:** Batch / Real-Time Scoring Ready (Python 3 Stdlib Reference Implementation)  
**Model:** L2-Regularized Logistic Regression (Interpretable Linear Log-Odds)

---

## 1. End-to-End Scoring Flow

1. **Ingestion (`app/data/applicants.csv`):** Reads structured applicant financial & credit-bureau attributes (`applicant_id` pseudonymous key).
2. **Leakage-Safe Feature Prep (`app/train_model.py`):**
   - Splits data deterministically (`70%` train / `30%` test, `seed=42`).
   - Fits feature `mean` and `std` **exclusively on the training split** and persists them in `app/artifacts/model.json`.
   - Explicitly drops `applicant_id`, `segment_code`, and `default_flag` from the model input matrix.
3. **Scoring (`sigmoid(bias + sum(w_j * z_j))`):** Outputs calibrated Probability of Default (`pd_score` in `[0, 1]`).
4. **Policy & Threshold Engine:** Maps `pd_score` to `Auto-Approve (< 0.15)`, `Manual Review (0.15–0.25)`, or `Recommend Decline (> 0.25)`.
5. **Reason-Code Generator (`app/report.py`):** Ranks per-applicant feature contributions `w_j * z_j` and surfaces the top-2 positive (risk-increasing) drivers in plain English.
6. **Human Override (HITL):** Underwriters can override any tier with a structured reason code.
7. **Audit Trail & Fairness Slicing (`app/evaluate.py`):** Logs `model_version`, `pd_score`, `reason_codes`, `human_decision`, and evaluates post-hoc approval/default parity across `segment_code` (`A`/`B`/`C`).

---

## 2. Data Dictionary

| Field | Type | Used in Model? | Range / Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `applicant_id` | `string` | No (Key) | `applicant_0001`..`2000` | Pseudonymous applicant identifier |
| `segment_code` | `string` | **No (Audit Only)** | `A`, `B`, `C` | Synthetic group for post-hoc fairness slicing only |
| `annual_income_eur` | `float` | Yes | `12,000–95,000` | Declared gross annual income (EUR) |
| `debt_to_income` | `float` | Yes | `0.05–0.72` | Monthly debt obligations / gross monthly income |
| `credit_history_months` | `int` | Yes | `6–240` | Age of oldest active credit line (months) |
| `credit_utilization` | `float` | Yes | `0.02–0.98` | Revolving balance / total credit limit |
| `late_payments_12m` | `int` | Yes | `0–5` | Count of 30+ DPD events in past 12 months |
| `employment_tenure_months` | `int` | Yes | `1–240` | Months with current employer / activity |
| `employment_stability_score` | `int` | Yes | `0, 1, 2` | `0`=Freelance, `1`=Fixed-Term, `2`=Permanent |
| `loan_amount_eur` | `float` | Yes | `1,500–35,000` | Requested principal (EUR) |
| `loan_term_months` | `int` | Yes | `12, 24, 36, 48, 60` | Requested repayment horizon |
| `default_flag` | `int` | Target (`y`) | `0` or `1` | `1` = 90+ DPD default within 12-month horizon |

---

## 3. Leakage Controls

1. **Train-Test Isolation:** Standardization parameters (`means`, `stds`) are computed solely from the `1,400` training rows; the `600` test rows never influence scaling or weights.
2. **No Post-Outcome Features:** Only application-time variables are included; post-origination payment behavior is excluded.
3. **Protected-Attribute Exclusion:** `segment_code` is strictly isolated from `FEATURE_NAMES` in `train_model.py`.
