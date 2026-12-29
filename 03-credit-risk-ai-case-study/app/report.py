"""Console KPI report, reason-code aggregation, and HTML dashboard builder (stdlib only)."""

import csv
import html
import json
from collections import Counter
from pathlib import Path

REASON_LABELS = {
    "annual_income_eur": "Low Declared Annual Income",
    "debt_to_income": "Elevated Debt-to-Income Ratio",
    "credit_history_months": "Short Credit History Length",
    "credit_utilization": "High Revolving Credit Utilization",
    "late_payments_12m": "Recent 12-Month Late Payments",
    "employment_tenure_months": "Short Employment Tenure",
    "employment_stability_score": "Non-Permanent Employment Type",
    "loan_amount_eur": "High Requested Loan Amount",
    "loan_term_months": "Extended Loan Term Exposure",
}


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    artifacts_dir = base_dir / "artifacts"
    eval_path = artifacts_dir / "evaluation_summary.json"
    pred_path = artifacts_dir / "test_predictions.csv"
    html_path = base_dir / "index.html"

    if not eval_path.exists() or not pred_path.exists():
        raise FileNotFoundError("Missing evaluation artifacts. Run train_model.py and evaluate.py first.")

    summary = json.loads(eval_path.read_text(encoding="utf-8"))
    with pred_path.open("r", encoding="utf-8") as f:
        preds = list(csv.DictReader(f))

    threshold = summary["chosen_threshold"]
    reason_counts = Counter()
    declined_count = 0

    for row in preds:
        if float(row["pd_score"]) >= threshold:
            declined_count += 1
            contribs = [
                (feat, float(row[f"contrib_{feat}"]))
                for feat in REASON_LABELS
            ]
            # Top 2 positive log-odds contributors driving higher PD
            contribs.sort(key=lambda x: x[1], reverse=True)
            for feat, val in contribs[:2]:
                if val > 0:
                    reason_counts[REASON_LABELS[feat]] += 1

    top_reasons = reason_counts.most_common(6)

    print("=== CREDIT RISK AI — TEST SET REPORT ===")
    print(f"Test Applicants          : {summary['test_rows']} (Base Default Rate: {summary['base_default_rate']*100:.2f}%)")
    print(f"ROC-AUC / KS / Gini      : {summary['roc_auc']:.4f} / {summary['ks_statistic']:.4f} / {summary['gini']:.4f}")
    print(f"Cutoff (Auto-Approve)    : PD < {threshold:.2f}")
    print(f"Approval Rate            : {summary['approval_rate']*100:.2f}% (Approved Default Rate: {summary['approved_default_rate']*100:.2f}%)")
    print(f"Precision / Recall       : {summary['precision']:.4f} / {summary['recall']:.4f}")
    print(f"Max Segment Approval Gap : {summary['max_segment_approval_gap']*100:.2f}%")
    print("Top Adverse Reason Codes :")
    for label, cnt in top_reasons:
        print(f"  - {label}: {cnt}")

    cal_rows = "\n".join(
        f"<tr><td>{html.escape(c['band'])}</td><td>{c['count']}</td>"
        f"<td>{c['avg_predicted_pd']*100:.2f}%</td><td>{c['observed_default_rate']*100:.2f}%</td></tr>"
        for c in summary["calibration_by_band"]
    )
    fair_rows = "\n".join(
        f"<tr><td>Segment {html.escape(f['segment_code'])}</td><td>{f['count']}</td>"
        f"<td>{f['approval_rate']*100:.2f}%</td><td>{f['overall_default_rate']*100:.2f}%</td>"
        f"<td>{f['approved_default_rate']*100:.2f}%</td></tr>"
        for f in summary["fairness_by_segment"]
    )
    trade_rows = "\n".join(
        f"<tr><td>PD &lt; {t['threshold']:.2f}</td><td>{t['approval_rate']*100:.1f}% ({t['approved_count']})</td>"
        f"<td>EUR {t['expected_loss_eur']:,.2f}</td><td>EUR {t['net_portfolio_eur']:,.2f}</td></tr>"
        for t in summary["threshold_tradeoff_hypotheses"]
    )
    reason_rows = "\n".join(
        f"<tr><td>{html.escape(lbl)}</td><td>{cnt}</td></tr>"
        for lbl, cnt in top_reasons
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Credit Risk AI — Model Evaluation &amp; Governance Dashboard</title>
  <style>
    :root {{ --ink: #111827; --muted: #6B7280; --border: #D1D5DB; --surface: #F9FAFB; --bg: #FFFFFF; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: "Inter", "Segoe UI", Arial, sans-serif; color: var(--ink); background: var(--bg); margin: 0; padding: 32px 24px; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; }}
    header {{ border-bottom: 2px solid var(--ink); padding-bottom: 16px; margin-bottom: 24px; }}
    h1 {{ margin: 0 0 4px; font-size: 24px; }}
    .sub {{ margin: 0; font-size: 13px; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; margin-bottom: 28px; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--ink); padding: 14px 16px; }}
    .card-label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px; }}
    .card-val {{ font-size: 20px; font-weight: 700; }}
    h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid var(--border); padding-bottom: 6px; margin: 28px 0 12px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 20px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ background: var(--surface); font-weight: 600; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>Credit Risk AI — Test-Set Evaluation &amp; EU AI Act Audit</h1>
      <p class="sub">Test Set: {summary['test_rows']} Synthetic Applicants | Logistic Regression (L2) | Seed: 42</p>
    </header>

    <section class="grid">
      <div class="card"><div class="card-label">Test ROC-AUC</div><div class="card-val">{summary['roc_auc']:.4f}</div></div>
      <div class="card"><div class="card-label">KS / Gini</div><div class="card-val">{summary['ks_statistic']:.3f} / {summary['gini']:.3f}</div></div>
      <div class="card"><div class="card-label">Approval Rate (PD &lt; {threshold:.2f})</div><div class="card-val">{summary['approval_rate']*100:.1f}%</div></div>
      <div class="card"><div class="card-label">Approved Default Rate</div><div class="card-val">{summary['approved_default_rate']*100:.2f}%</div></div>
      <div class="card"><div class="card-label">Max Segment Gap</div><div class="card-val">{summary['max_segment_approval_gap']*100:.2f}%</div></div>
    </section>

    <h2>Score-Band Calibration (Test Set)</h2>
    <table>
      <tr><th>PD Band</th><th>Applicants</th><th>Avg Predicted PD</th><th>Observed Default Rate</th></tr>
      {cal_rows}
    </table>

    <h2>Threshold Trade-Off (LGD=60%, Margin=8% Hypotheses)</h2>
    <table>
      <tr><th>Cutoff</th><th>Approval Rate</th><th>Expected Loss</th><th>Net Portfolio Value</th></tr>
      {trade_rows}
    </table>

    <h2>Fairness Slicing by Synthetic Segment (Post-Hoc Only)</h2>
    <table>
      <tr><th>Segment</th><th>Count</th><th>Approval Rate</th><th>Overall Default Rate</th><th>Approved Default Rate</th></tr>
      {fair_rows}
    </table>

    <h2>Top Adverse Reason Codes (n={declined_count} Flagged/Declined)</h2>
    <table>
      <tr><th>Reason Code</th><th>Occurrences in Top-2 Drivers</th></tr>
      {reason_rows}
    </table>
  </div>
</body>
</html>
"""
    html_path.write_text(page_html, encoding="utf-8")
    print(f"Dashboard written to {html_path}")


if __name__ == "__main__":
    main()
