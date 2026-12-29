# Business Case: Credit Risk AI Underwriting Platform

> **Note:** All financial projections, loss-reduction percentages, pricing, and ROI figures below are **hypotheses** for portfolio evaluation—not audited commercial actuals.

---

## 1. Value Model: Loss Reduction & Ops Efficiency

Digital lenders balancing growth and credit quality face two direct P&L leaks:
1. **Credit Losses from Uncalibrated Rules:** Static scorecards miss nonlinear combinations of high utilization + elevated DTI, leading to avoidable 90+ DPD defaults.
2. **Manual Underwriting Bottlenecks:** Reviewing 100% of applications manually costs ~EUR 12–18 per file in analyst time and causes 24–48 hour drop-offs in digital conversion.

### Value Creation Hypotheses (Mid-Size Lender: 5,000 Applications/Month)
- **Ops Efficiency:** Auto-approving low-risk applications (`PD < 0.15`, ~55–65% of volume) reduces manual underwriting hours by **~60%**, saving an estimated **EUR 18,000–25,000/month** in analyst capacity.
- **Credit Loss Reduction:** Replacing static rules with calibrated PD + threshold optimization is hypothesized to cut approved portfolio default losses by **10–15% relative** while preserving approval volume.

---

## 2. SaaS Pricing & Go-To-Market Sketch (If Commercialized)

| Tier | Target Client | Monthly Fee (Hypothesis) | Scope |
| :--- | :--- | :--- | :--- |
| **Core Scoring** | Fintechs / Credit Brokers (< 5k apps/mo) | **EUR 950 / month** | API scoring + reason codes + audit log export |
| **Enterprise Governance** | Mid-size Lenders / Banks (5k–50k apps/mo) | **EUR 2,800 / month** | Custom calibration, EU AI Act Annex III dossier, PSI drift & fairness monitoring |

### GTM Phases
1. **Phase 1 (Shadow Pilot):** Run alongside existing underwriting for 30 days on historical + live applications to prove AUC lift and calibration.
2. **Phase 2 (Grey-Zone Triage):** Enable automated `PD < 0.15` fast-track with 5% QA sampling.
3. **Phase 3 (Full Governance Suite):** Integrate monthly vintage back-testing and automated EU AI Act compliance reporting.

---

## 3. ROI Hypothesis & Key Risks

- **ROI Hypothesis:** For a mid-size lender on the **EUR 2,800/month** Enterprise tier, conservative ops savings alone (EUR 18,000/month) represent a **> 6x gross ROI hypothesis**, excluding credit-loss avoidance.
- **Key Risks:**
  - *Regulatory audit failure if documentation lags model updates* -> Mitigated by automated `model.json` versioning and immutable audit logs.
  - *Model drift during macroeconomic downturns* -> Mitigated by monthly PSI gates and human-in-the-loop override controls.
