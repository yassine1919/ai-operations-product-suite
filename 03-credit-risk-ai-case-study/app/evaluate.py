"""Test-set evaluation: AUC, KS, Gini, calibration, fairness, and threshold trade-off (stdlib only)."""

import csv
import json
from pathlib import Path

CHOSEN_THRESHOLD = 0.18
LGD_HYPOTHESIS = 0.60
MARGIN_RATE_HYPOTHESIS = 0.08


def compute_auc_ks(y_true: list, y_score: list) -> tuple:
    paired = sorted(zip(y_score, y_true), key=lambda x: x[0], reverse=True)
    pos_total = sum(y_true)
    neg_total = len(y_true) - pos_total
    if pos_total == 0 or neg_total == 0:
        return 0.5, 0.0

    tp = 0
    fp = 0
    prev_tpr = 0.0
    prev_fpr = 0.0
    auc = 0.0
    max_ks = 0.0

    for _, y in paired:
        if y == 1:
            tp += 1
        else:
            fp += 1
        tpr = tp / pos_total
        fpr = fp / neg_total
        auc += (fpr - prev_fpr) * (tpr + prev_tpr) / 2.0
        max_ks = max(max_ks, abs(tpr - fpr))
        prev_tpr, prev_fpr = tpr, fpr

    return auc, max_ks


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    artifacts_dir = base_dir / "artifacts"
    pred_path = artifacts_dir / "test_predictions.csv"

    if not pred_path.exists():
        raise FileNotFoundError(f"Missing {pred_path}. Run train_model.py first.")

    with pred_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    y_true = [int(r["actual_default"]) for r in rows]
    y_score = [float(r["pd_score"]) for r in rows]

    auc, ks = compute_auc_ks(y_true, y_score)
    gini = 2.0 * auc - 1.0

    # Confusion matrix at CHOSEN_THRESHOLD (predict default if pd_score >= CHOSEN_THRESHOLD)
    tp = sum(1 for y, p in zip(y_true, y_score) if p >= CHOSEN_THRESHOLD and y == 1)
    fp = sum(1 for y, p in zip(y_true, y_score) if p >= CHOSEN_THRESHOLD and y == 0)
    fn = sum(1 for y, p in zip(y_true, y_score) if p < CHOSEN_THRESHOLD and y == 1)
    tn = sum(1 for y, p in zip(y_true, y_score) if p < CHOSEN_THRESHOLD and y == 0)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    approval_rate = (tn + fn) / len(rows)
    approved_default_rate = fn / (tn + fn) if (tn + fn) else 0.0

    # Calibration by PD score band
    bands = [
        ("0.00-0.05", 0.00, 0.05),
        ("0.05-0.10", 0.05, 0.10),
        ("0.10-0.18", 0.10, 0.18),
        ("0.18-0.30", 0.18, 0.30),
        ("0.30-1.00", 0.30, 1.01),
    ]
    calibration = []
    for label, lo, hi in bands:
        sub = [r for r in rows if lo <= float(r["pd_score"]) < hi]
        n = len(sub)
        avg_pd = sum(float(r["pd_score"]) for r in sub) / n if n else 0.0
        obs_dr = sum(int(r["actual_default"]) for r in sub) / n if n else 0.0
        calibration.append({
            "band": label,
            "count": n,
            "avg_predicted_pd": round(avg_pd, 4),
            "observed_default_rate": round(obs_dr, 4),
        })

    # Fairness slicing by segment_code (A/B/C) - post-hoc audit only
    fairness = []
    for seg in ("A", "B", "C"):
        sub = [r for r in rows if r["segment_code"] == seg]
        n = len(sub)
        approved = [r for r in sub if float(r["pd_score"]) < CHOSEN_THRESHOLD]
        app_rate = len(approved) / n if n else 0.0
        obs_dr = sum(int(r["actual_default"]) for r in sub) / n if n else 0.0
        app_dr = sum(int(r["actual_default"]) for r in approved) / len(approved) if approved else 0.0
        fairness.append({
            "segment_code": seg,
            "count": n,
            "approval_rate": round(app_rate, 4),
            "overall_default_rate": round(obs_dr, 4),
            "approved_default_rate": round(app_dr, 4),
        })
    max_approval_gap = max(f["approval_rate"] for f in fairness) - min(f["approval_rate"] for f in fairness)

    # Expected-loss vs approval trade-off across candidate thresholds (hypotheses labelled)
    tradeoff = []
    for th in (0.10, 0.12, 0.15, 0.18, 0.22, 0.28):
        app_rows = [r for r in rows if float(r["pd_score"]) < th]
        app_pct = len(app_rows) / len(rows)
        exp_interest = sum(float(r["loan_amount_eur"]) * MARGIN_RATE_HYPOTHESIS for r in app_rows if int(r["actual_default"]) == 0)
        exp_loss = sum(float(r["loan_amount_eur"]) * LGD_HYPOTHESIS for r in app_rows if int(r["actual_default"]) == 1)
        net_portfolio_eur = round(exp_interest - exp_loss, 2)
        tradeoff.append({
            "threshold": th,
            "approval_rate": round(app_pct, 4),
            "approved_count": len(app_rows),
            "expected_loss_eur": round(exp_loss, 2),
            "net_portfolio_eur": net_portfolio_eur,
        })

    summary = {
        "test_rows": len(rows),
        "base_default_rate": round(sum(y_true) / len(rows), 4),
        "roc_auc": round(auc, 4),
        "naive_baseline_auc": 0.5000,
        "ks_statistic": round(ks, 4),
        "gini": round(gini, 4),
        "chosen_threshold": CHOSEN_THRESHOLD,
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "approval_rate": round(approval_rate, 4),
        "approved_default_rate": round(approved_default_rate, 4),
        "calibration_by_band": calibration,
        "fairness_by_segment": fairness,
        "max_segment_approval_gap": round(max_approval_gap, 4),
        "threshold_tradeoff_hypotheses": tradeoff,
    }

    out_path = artifacts_dir / "evaluation_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(
        f"Test Evaluation (n={len(rows)}): AUC={auc:.4f} (vs 0.5000 naive), "
        f"KS={ks:.4f}, Gini={gini:.4f}, Approval={approval_rate*100:.1f}% "
        f"@ PD<{CHOSEN_THRESHOLD}, Approved Default={approved_default_rate*100:.2f}%, "
        f"Max Segment Approval Gap={max_approval_gap*100:.2f}%."
    )


if __name__ == "__main__":
    main()
