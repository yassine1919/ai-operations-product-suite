# 03 — Credit Risk AI Case Study (Cross-Track: AI BA + Data Product)

**Role Alignment:** AI Product Business Analyst | Data Product Developer  
**Domain:** Regulated Consumer Credit Underwriting (EU AI Act Annex III High-Risk)  
**Stack:** Python 3 (Standard Library Only — Logistic Regression GD + Calibration + Fairness Audit + HTML Dashboard)  

---

## 1. Executive Overview

### Business Problem
Consumer lenders and embedded-finance teams face a dual challenge: manual underwriting cannot scale to high-volume digital applications, while opaque "black-box" ML models fail regulatory scrutiny under the **EU AI Act (Annex III, Section 5(b))** and **GDPR Article 22** (right to explanation and human intervention).

### Solution
This case study delivers a complete, runnable, zero-dependency **Interpretable Credit Risk AI Product**:
1. **Business & Product Framing:** Quantified KPI hypotheses, MoSCoW backlog, decision policy, and UAT gates.
2. **Leakage-Safe Scoring Pipeline:** Synthetic dataset (`2,000` applicants), train-only standardization, L2-regularized Logistic Regression trained via gradient descent, and exact linear reason codes.
3. **Honest Evaluation & Fairness Audit:** Out-of-sample test metrics (`AUC`, `KS`, `Gini`, score-band calibration, expected-loss vs. approval trade-off) and post-hoc fairness slicing across synthetic `segment_code` (`A`/`B`/`C`).
4. **EU AI Act Governance:** Annex III High-Risk compliance mapping, human-in-the-loop (HITL) override protocol, audit logging, and drift monitoring.

---

## 2. How to Run (Windows / Linux / macOS — Python 3.9+ Stdlib Only)

From `03-credit-risk-ai-case-study/`:

```powershell
python app/generate_data.py
python app/train_model.py
python app/evaluate.py
python app/report.py
```

Open `app/index.html` in any browser to inspect the self-contained evaluation dashboard.

---

## 3. Artifact Navigation

| Artifact | Purpose | Link |
| :--- | :--- | :--- |
| **BRD / PRD** | Objectives, KPI hypotheses, user stories, MoSCoW, decision policy, risks & UAT plan. | [docs/brd-prd.md](./docs/brd-prd.md) |
| **System Architecture** | End-to-end scoring flow, data dictionary, leakage controls, and audit trail. | [docs/architecture.md](./docs/architecture.md) |
| **Architecture Diagram** | Mermaid flowchart from ingestion to HITL override and fairness slicing. | [diagrams/scoring-architecture.mmd](./diagrams/scoring-architecture.mmd) |
| **EU AI Act Governance** | Annex III High-Risk obligations, model card, HITL override, audit fields, drift plan. | [docs/governance-eu-ai-act.md](./docs/governance-eu-ai-act.md) |
| **Business Case** | Loss-reduction & ops-efficiency model, SaaS pricing/GTM sketch, ROI hypotheses. | [docs/business-case.md](./docs/business-case.md) |
| **Data Generator** | Deterministic (`seed=42`) synthetic generator (`2,000` applicants). | [app/generate_data.py](./app/generate_data.py) |
| **Model Trainer** | Train-only standardization + Logistic Regression (GD + L2) + reason-code contributions. | [app/train_model.py](./app/train_model.py) |
| **Evaluator** | Test-set AUC, KS, Gini, calibration, fairness gaps, and threshold trade-off. | [app/evaluate.py](./app/evaluate.py) |
| **Report & Dashboard** | Console KPI summary, reason-code aggregation, and `app/index.html` builder. | [app/report.py](./app/report.py) |
| **Run Evidence** | Exact commands executed, row counts, observed test metrics, and fixes. | [app/RUN_EVIDENCE.md](./app/RUN_EVIDENCE.md) |

## Dashboard

![Credit Risk dashboard](screenshots/dashboard.svg)
