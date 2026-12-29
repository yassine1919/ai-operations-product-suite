"""Orchestration dashboard (light teal/navy) and SVG capture generator (stdlib only)."""

import html
import json
from collections import Counter
from pathlib import Path


def build_svg(summary: dict, action_counts: list) -> str:
    """Render a crisp 1200x720 light-teal/navy orchestration SVG capture."""
    max_cnt = max((c for _, c in action_counts), default=1)
    bars = []
    for idx, (act, cnt) in enumerate(action_counts[:5]):
        y = 330 + idx * 54
        w = int((cnt / max_cnt) * 420)
        bars.append(
            f'<text x="48" y="{y + 18}" fill="#0F172A" font-size="12" font-family="monospace">{html.escape(act)}</text>'
            f'<rect x="300" y="{y}" width="{w}" height="24" rx="4" fill="#0D9488"/>'
            f'<text x="{310 + w}" y="{y + 17}" fill="#0F172A" font-size="12" font-weight="bold" font-family="monospace">{cnt}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">
  <rect width="1200" height="720" fill="#F8FAFC"/>
  <rect x="24" y="24" width="1152" height="84" rx="6" fill="#0F172A"/>
  <text x="48" y="60" fill="#FFFFFF" font-size="22" font-weight="bold" font-family="Segoe UI, Arial, sans-serif">TP COPILOT — WORKFLOW ORCHESTRATION &amp; RAG EVALUATION</text>
  <text x="48" y="86" fill="#5EEAD4" font-size="12" font-family="monospace">40 Synthetic SOPs | BM25 + Confidence Gate + PII Redaction + HITL Escalation Queue | Seed: 42</text>

  <!-- KPI Cards -->
  <rect x="24" y="128" width="218" height="106" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <rect x="24" y="128" width="218" height="4" rx="2" fill="#0D9488"/>
  <text x="40" y="156" fill="#475569" font-size="11" font-family="Segoe UI, Arial, sans-serif">HIT RATE @ 3</text>
  <text x="40" y="194" fill="#0F172A" font-size="28" font-weight="bold" font-family="monospace">{summary['hit_rate_at_3']*100:.1f}%</text>
  <text x="40" y="216" fill="#0D9488" font-size="11" font-family="monospace">MRR: {summary['mrr']:.3f} (n={summary['ir_evaluated_cases']})</text>

  <rect x="257" y="128" width="218" height="106" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <rect x="257" y="128" width="218" height="4" rx="2" fill="#4F46E5"/>
  <text x="273" y="156" fill="#475569" font-size="11" font-family="Segoe UI, Arial, sans-serif">ESCALATION PRECISION</text>
  <text x="273" y="194" fill="#0F172A" font-size="28" font-weight="bold" font-family="monospace">{summary['escalation_precision']*100:.1f}%</text>
  <text x="273" y="216" fill="#4F46E5" font-size="11" font-family="monospace">{summary['escalated_count']} cases escalated</text>

  <rect x="490" y="128" width="218" height="106" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <rect x="490" y="128" width="218" height="4" rx="2" fill="#0D9488"/>
  <text x="506" y="156" fill="#475569" font-size="11" font-family="Segoe UI, Arial, sans-serif">CITATION COMPLIANCE</text>
  <text x="506" y="194" fill="#0F172A" font-size="28" font-weight="bold" font-family="monospace">{summary['citation_compliance_rate']*100:.1f}%</text>
  <text x="506" y="216" fill="#0D9488" font-size="11" font-family="monospace">Uncited answers: {summary['no_answer_without_citation_rate']*100:.1f}%</text>

  <rect x="723" y="128" width="218" height="106" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <rect x="723" y="128" width="218" height="4" rx="2" fill="#0284C7"/>
  <text x="739" y="156" fill="#475569" font-size="11" font-family="Segoe UI, Arial, sans-serif">P95 ORCHESTRATION LATENCY</text>
  <text x="739" y="194" fill="#0F172A" font-size="28" font-weight="bold" font-family="monospace">{summary['p95_latency_ms']:.2f} ms</text>
  <text x="739" y="216" fill="#475569" font-size="11" font-family="monospace">Mean: {summary['mean_latency_ms']:.2f} ms</text>

  <rect x="956" y="128" width="220" height="106" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <rect x="956" y="128" width="220" height="4" rx="2" fill="#DC2626"/>
  <text x="972" y="156" fill="#475569" font-size="11" font-family="Segoe UI, Arial, sans-serif">PII / PCI REDACTIONS</text>
  <text x="972" y="194" fill="#0F172A" font-size="28" font-weight="bold" font-family="monospace">{summary['total_pii_redactions']}</text>
  <text x="972" y="216" fill="#DC2626" font-size="11" font-family="monospace">{summary['learning_loop_candidates']} learning-loop items</text>

  <!-- Routing Distribution Panel -->
  <rect x="24" y="256" width="760" height="360" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="48" y="290" fill="#0F172A" font-size="14" font-weight="bold" font-family="Segoe UI, Arial, sans-serif">WORKFLOW ROUTING DISTRIBUTION (n={summary['total_cases']} TEST CASES)</text>
  {"".join(bars)}

  <!-- Architecture Guardrails Panel -->
  <rect x="804" y="256" width="372" height="360" rx="6" fill="#0F172A"/>
  <text x="828" y="290" fill="#5EEAD4" font-size="14" font-weight="bold" font-family="Segoe UI, Arial, sans-serif">ORCHESTRATION GUARDRAILS</text>
  <text x="828" y="330" fill="#E2E8F0" font-size="12" font-family="monospace">1. Pre-Retrieval PII/PCI Masking</text>
  <text x="828" y="362" fill="#E2E8F0" font-size="12" font-family="monospace">2. Past-Escalation Reuse Check</text>
  <text x="828" y="394" fill="#E2E8F0" font-size="12" font-family="monospace">3. Solution A -> Solution B Fallback</text>
  <text x="828" y="426" fill="#E2E8F0" font-size="12" font-family="monospace">4. Supervisor Access-Level Gate</text>
  <text x="828" y="458" fill="#E2E8F0" font-size="12" font-family="monospace">5. Mandatory [SOP-XXX] Citations</text>
  <text x="828" y="490" fill="#E2E8F0" font-size="12" font-family="monospace">6. Completeness-Checked Escalation</text>
  <text x="828" y="522" fill="#E2E8F0" font-size="12" font-family="monospace">7. JSONL Audit Trail &amp; Learning Loop</text>

  <rect x="24" y="636" width="1152" height="60" rx="6" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="48" y="671" fill="#475569" font-size="12" font-family="monospace">Generated by app/report.py from synthetic evaluation runs (KnowledgeAdapter | ScreenshotOCRAdapter | ChannelAdapter)</text>
</svg>"""


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    artifacts_dir = base_dir / "artifacts"
    summary_path = artifacts_dir / "eval_summary.json"
    runs_path = artifacts_dir / "case_runs.json"
    html_path = base_dir / "index.html"
    svg_dir = base_dir.parent / "screenshots"
    svg_dir.mkdir(parents=True, exist_ok=True)
    svg_path = svg_dir / "dashboard.svg"

    if not summary_path.exists() or not runs_path.exists():
        raise FileNotFoundError("Missing evaluation artifacts. Run evaluate.py first.")

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    runs = json.loads(runs_path.read_text(encoding="utf-8"))

    action_counts = Counter(r["action"] for r in runs).most_common()

    print("=== TP COPILOT ORCHESTRATION — EVALUATION REPORT ===")
    print(f"Test Cases               : {summary['total_cases']} ({summary['ir_evaluated_cases']} with ground-truth SOP)")
    print(f"Hit Rate @ 3             : {summary['hit_rate_at_3']*100:.2f}%")
    print(f"MRR                      : {summary['mrr']:.4f}")
    print(f"Escalation Precision     : {summary['escalation_precision']*100:.2f}% ({summary['escalated_count']} escalated)")
    print(f"Citation Compliance      : {summary['citation_compliance_rate']*100:.2f}% (Uncited: {summary['no_answer_without_citation_rate']*100:.2f}%)")
    print(f"Latency (Mean / P95)     : {summary['mean_latency_ms']:.3f} ms / {summary['p95_latency_ms']:.3f} ms")
    print(f"PII Redactions           : {summary['total_pii_redactions']}")

    svg_path.write_text(build_svg(summary, action_counts), encoding="utf-8")

    case_rows = "\n".join(
        f"<tr><td>{html.escape(r['case_id'])}</td><td>{html.escape(r['category'])}</td>"
        f"<td>{r['top_score']:.2f} ({html.escape(r['confidence_tier'])})</td>"
        f"<td><span class='badge badge-{html.escape(r['action']).lower()}'>{html.escape(r['action'])}</span></td>"
        f"<td>{html.escape(', '.join(r['citations']) or 'ESCALATED')}</td>"
        f"<td>{r['latency_ms']:.2f} ms</td></tr>"
        for r in runs
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TP Copilot — Workflow Orchestration Dashboard</title>
  <style>
    :root {{ --bg: #F8FAFC; --navy: #0F172A; --teal: #0D9488; --indigo: #4F46E5; --red: #DC2626; --border: #CBD5E1; --ink: #0F172A; --muted: #475569; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 28px 24px; background: var(--bg); color: var(--ink); font-family: "Segoe UI", Arial, sans-serif; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    header {{ background: var(--navy); color: #FFF; padding: 18px 22px; border-radius: 6px; margin-bottom: 20px; }}
    h1 {{ margin: 0 0 4px; font-size: 21px; }}
    .sub {{ margin: 0; font-size: 12px; color: #5EEAD4; font-family: monospace; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 12px; margin-bottom: 24px; }}
    .card {{ background: #FFF; border: 1px solid var(--border); border-top: 4px solid var(--teal); border-radius: 6px; padding: 14px 16px; }}
    .card--indigo {{ border-top-color: var(--indigo); }}
    .card--red {{ border-top-color: var(--red); }}
    .lbl {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px; }}
    .val {{ font-size: 22px; font-weight: 700; font-family: monospace; }}
    .meta {{ font-size: 11px; color: var(--muted); font-family: monospace; margin-top: 4px; }}
    h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.07em; border-bottom: 2px solid var(--border); padding-bottom: 6px; margin: 24px 0 12px; }}
    table {{ width: 100%; border-collapse: collapse; background: #FFF; font-size: 12.5px; border: 1px solid var(--border); }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ background: #F1F5F9; font-weight: 600; }}
    .badge {{ display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-family: monospace; background: #E2E8F0; }}
    .badge-escalate_channel {{ background: #FEE2E2; color: #991B1B; }}
    .badge-answer_solution_a, .badge-answer_solution_b {{ background: #CCFBF1; color: #115E59; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>TP Copilot — Agent-Assist Workflow Orchestration</h1>
      <p class="sub">40 Synthetic SOPs | BM25 + Confidence Gate + PII Redaction + HITL Escalation | Seed: 42</p>
    </header>
    <section class="grid">
      <div class="card"><div class="lbl">Hit Rate @ 3</div><div class="val">{summary['hit_rate_at_3']*100:.1f}%</div><div class="meta">MRR: {summary['mrr']:.3f}</div></div>
      <div class="card card--indigo"><div class="lbl">Escalation Precision</div><div class="val">{summary['escalation_precision']*100:.1f}%</div><div class="meta">{summary['escalated_count']} escalated</div></div>
      <div class="card"><div class="lbl">Citation Compliance</div><div class="val">{summary['citation_compliance_rate']*100:.1f}%</div><div class="meta">Uncited: {summary['no_answer_without_citation_rate']*100:.1f}%</div></div>
      <div class="card"><div class="lbl">P95 Latency</div><div class="val">{summary['p95_latency_ms']:.2f} ms</div><div class="meta">Mean: {summary['mean_latency_ms']:.2f} ms</div></div>
      <div class="card card--red"><div class="lbl">PII Redactions</div><div class="val">{summary['total_pii_redactions']}</div><div class="meta">{summary['learning_loop_candidates']} learning items</div></div>
    </section>
    <h2>Case-by-Case Orchestration Trace (n={summary['total_cases']})</h2>
    <table>
      <tr><th>Case ID</th><th>Category</th><th>Score (Tier)</th><th>Action</th><th>Citations</th><th>Latency</th></tr>
      {case_rows}
    </table>
  </div>
</body>
</html>
"""
    html_path.write_text(page_html, encoding="utf-8")
    print(f"Dashboard written to {html_path} and capture to {svg_path}")


if __name__ == "__main__":
    main()
