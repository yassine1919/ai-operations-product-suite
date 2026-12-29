# Run Evidence: Credit Risk AI Case Study

**Seed:** `42` (deterministic) | **Runtime:** Python 3.9.7 (standard library only)

---

## 1. Exact Commands Executed

Executed from `03-credit-risk-ai-case-study/`:

```powershell
python app/generate_data.py
python app/train_model.py
python app/evaluate.py
python app/report.py
```

All four commands exited with code `0` on Windows.

---

## 2. Dataset & Artifact Row Counts

| Artifact | Count / Size | Notes |
| :--- | :--- | :--- |
| `app/data/applicants.csv` | **2,000** rows | `181` defaults (`9.05%` base rate, target `8–12%`) |
| Training Split (70%) | **1,400** rows | Standardization (`means`, `stds`) fitted on train only |
| Test Split (30%) | **600** rows | `61` defaults (`10.17%` test base rate) |
| `app/artifacts/test_predictions.csv` | **600** rows | Includes `pd_score` + 9 per-feature log-odds contributions |

---

## 3. Observed Test-Set Headline Metrics

```text
=== CREDIT RISK AI — TEST SET REPORT ===
Test Applicants          : 600 (Base Default Rate: 10.17%)
ROC-AUC / KS / Gini      : 0.8449 / 0.5837 / 0.6897
Cutoff (Auto-Approve)    : PD < 0.18
Approval Rate            : 82.17% (Approved Default Rate: 4.67%)
Precision / Recall       : 0.3551 / 0.6230
Max Segment Approval Gap : 6.10%
Top Adverse Reason Codes :
  - Short Credit History Length: 58
  - Recent 12-Month Late Payments: 53
  - Elevated Debt-to-Income Ratio: 29
  - Low Declared Annual Income: 29
  - High Revolving Credit Utilization: 16
  - Non-Permanent Employment Type: 15
```

- **Sanity Check:** Test ROC-AUC (`0.8449`) beats the naive `0.5000` baseline by `+0.3449`.

---

## 4. Issues Caught & Honest Limitations

1. **Base-rate calibration:** Initial generator intercept (`-3.15`) yielded a `6.75%` overall default rate (below the `8–12%` target). Adjusted intercept to `-2.65` in `app/generate_data.py` and re-ran the full pipeline, yielding `9.05%` overall (`10.17%` test).
2. **Remaining limitations (honest):**
   - Data is 100% synthetic; real credit-bureau distributions, missingness, and macroeconomic cycles are not modeled.
   - `segment_code` (`A`/`B`/`C`) is synthetically independent of default, so the `6.10%` approval-rate gap reflects finite-sample variance (`n=600`) rather than real-world proxy bias.
   - Expected-loss trade-off calculations use explicit **hypotheses** (`LGD = 60%`, `net margin = 8%`).
