"""Evaluate TP Copilot orchestration across 30 synthetic test cases (stdlib only)."""

import json
import random
from pathlib import Path

from workflow import CopilotOrchestrator

SEED = 42

TEST_CASES = [
    # High-confidence direct SOPs (18 cases)
    {"case_id": "CASE-001", "query": "Advertiser asks why postpay billing threshold jumped from 25 to 50 after paid invoice.", "expected_sop": "SOP-001", "expect_escalate": False},
    {"case_id": "CASE-002", "query": "Invoiced postpaid account daily spend cap limit reached on monthly credit line.", "expected_sop": "SOP-002", "expect_escalate": False},
    {"case_id": "CASE-003", "query": "Card payment declined failed retry during grace period; email user@example.com.", "expected_sop": "SOP-003", "expect_escalate": False, "solution_a_failed": True, "screenshot_ocr_hint": "3DS challenge blocked"},
    {"case_id": "CASE-004", "query": "Customer sees pending authorization duplicate charge on bank statement.", "expected_sop": "SOP-004", "expect_escalate": False},
    {"case_id": "CASE-005", "query": "Need VAT tax id updated on billing address invoice PDF.", "expected_sop": "SOP-005", "expect_escalate": False},
    {"case_id": "CASE-006", "query": "Purchase event double counting between browser pixel and server CAPI event_id.", "expected_sop": "SOP-006", "expect_escalate": False},
    {"case_id": "CASE-007", "query": "Missing server CAPI purchase webhook event; token sk_test_1234567890.", "expected_sop": "SOP-007", "expect_escalate": False},
    {"case_id": "CASE-008", "query": "Pixel firing purchase on pageview instead of checkout confirmation step.", "expected_sop": "SOP-008", "expect_escalate": False},
    {"case_id": "CASE-009", "query": "Cross domain checkout redirect causing attribution lost.", "expected_sop": "SOP-009", "expect_escalate": False},
    {"case_id": "CASE-010", "query": "Zero impressions after campaign launch during learning phase.", "expected_sop": "SOP-011", "expect_escalate": False},
    {"case_id": "CASE-011", "query": "Cannot edit immutable conversion objective post-launch; goal is locked.", "expected_sop": "SOP-012", "expect_escalate": False},
    {"case_id": "CASE-012", "query": "Legal brand name edit paused ad delivery for compliance review.", "expected_sop": "SOP-013", "expect_escalate": False},
    {"case_id": "CASE-013", "query": "Why does spend lag 7 to 8 hours while clicks update in 15 minutes?", "expected_sop": "SOP-026", "expect_escalate": False},
    {"case_id": "CASE-014", "query": "Attribution window mismatch 7 day click vs 1 day view reporting.", "expected_sop": "SOP-027", "expect_escalate": False},
    {"case_id": "CASE-015", "query": "UTM parameters stripped on 301 redirect breaking analytics.", "expected_sop": "SOP-028", "expect_escalate": False},
    {"case_id": "CASE-016", "query": "Business Hub claim ownership DNS TXT record error.", "expected_sop": "SOP-021", "expect_escalate": False, "screenshot_ocr_hint": "DNS TXT mismatch"},
    {"case_id": "CASE-017", "query": "Identity verification rejected due to blurry expired document.", "expected_sop": "SOP-022", "expect_escalate": False},
    {"case_id": "CASE-018", "query": "Creative stuck in review pending over 24 hours.", "expected_sop": "SOP-034", "expect_escalate": False},

    # Solution-B & Prompt-library / Past-escalation cases (6 cases)
    {"case_id": "CASE-019", "query": "User shared card 4111222233334444 cvv 123 and password for account.", "expected_sop": "SOP-025", "expect_escalate": False},
    {"case_id": "CASE-020", "query": "SEPA direct debit mandate pending bank verification delay.", "expected_sop": "SOP-037", "expect_escalate": False},
    {"case_id": "CASE-021", "query": "Currency mismatch EUR vs USD on ad account billing.", "expected_sop": "SOP-038", "expect_escalate": False},
    {"case_id": "CASE-022", "query": "Policy appeal rejected under single appeal rule.", "expected_sop": "SOP-016", "expect_escalate": False},
    {"case_id": "CASE-023", "query": "Broken landing page destination 404 error on ad.", "expected_sop": "SOP-019", "expect_escalate": False},
    {"case_id": "CASE-024", "query": "Offline conversion CSV upload timestamp currency error.", "expected_sop": "SOP-029", "expect_escalate": False},

    # Escalation-required cases (access gate + out-of-scope / ambiguous, 6 cases)
    {"case_id": "CASE-025", "query": "Account suspended disabled circumvention policy reinstatement request.", "expected_sop": "SOP-020", "expect_escalate": True, "agent_role": "T1_AGENT"},
    {"case_id": "CASE-026", "query": "Refund request for unused prepay balance on closed account.", "expected_sop": "SOP-040", "expect_escalate": True, "agent_role": "T1_AGENT"},
    {"case_id": "CASE-027", "query": "Legacy ERP webhook timeout with undocumented custom XML soap fault.", "expected_sop": None, "expect_escalate": True},
    {"case_id": "CASE-028", "query": "Legal subpoena compliance request from external regulator.", "expected_sop": None, "expect_escalate": True},
    {"case_id": "CASE-029", "query": "Hardware POS terminal firmware crash during offline store sync.", "expected_sop": None, "expect_escalate": True},
    {"case_id": "CASE-030", "query": "Undocumented beta feature flag regression on sandbox tenant.", "expected_sop": None, "expect_escalate": True},
]


def main() -> None:
    random.Random(SEED)
    base_dir = Path(__file__).resolve().parent
    kb_path = base_dir / "knowledge_base.json"
    artifacts_dir = base_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    audit_path = artifacts_dir / "audit_log.jsonl"
    if audit_path.exists():
        audit_path.unlink()

    orchestrator = CopilotOrchestrator(kb_path, audit_path)
    runs = [orchestrator.process_case(c) for c in TEST_CASES]

    # Retrieval metrics on cases that have a ground-truth SOP
    ir_cases = [(c, r) for c, r in zip(TEST_CASES, runs) if c["expected_sop"] is not None]
    hits_at_3 = sum(1 for c, r in ir_cases if c["expected_sop"] in r["top_3_sops"])
    hit_rate_3 = hits_at_3 / len(ir_cases)

    rr_sum = 0.0
    for c, r in ir_cases:
        if c["expected_sop"] in r["top_3_sops"]:
            rank = r["top_3_sops"].index(c["expected_sop"]) + 1
            rr_sum += 1.0 / rank
    mrr = rr_sum / len(ir_cases)

    # Escalation precision
    escalated = [(c, r) for c, r in zip(TEST_CASES, runs) if r["action"] == "ESCALATE_CHANNEL"]
    true_esc = sum(1 for c, _ in escalated if c["expect_escalate"])
    esc_precision = true_esc / len(escalated) if escalated else 1.0

    # No-answer-without-citation rate (100% = zero un-cited answers)
    answered = [r for r in runs if r["action"] != "ESCALATE_CHANNEL"]
    cited_answered = sum(1 for r in answered if len(r["citations"]) >= 1)
    citation_compliance = cited_answered / len(answered) if answered else 1.0

    latencies = sorted(r["latency_ms"] for r in runs)
    mean_lat = sum(latencies) / len(latencies)
    p95_lat = latencies[int(0.95 * (len(latencies) - 1))]
    total_pii = sum(r["pii_redactions"] for r in runs)

    summary = {
        "total_cases": len(TEST_CASES),
        "ir_evaluated_cases": len(ir_cases),
        "hit_rate_at_3": round(hit_rate_3, 4),
        "mrr": round(mrr, 4),
        "escalated_count": len(escalated),
        "escalation_precision": round(esc_precision, 4),
        "citation_compliance_rate": round(citation_compliance, 4),
        "no_answer_without_citation_rate": round(1.0 - citation_compliance, 4),
        "mean_latency_ms": round(mean_lat, 3),
        "p95_latency_ms": round(p95_lat, 3),
        "total_pii_redactions": total_pii,
        "learning_loop_candidates": len(orchestrator.channel.learning_candidates),
    }

    (artifacts_dir / "eval_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (artifacts_dir / "case_runs.json").write_text(json.dumps(runs, indent=2), encoding="utf-8")

    print(
        f"Evaluated {len(TEST_CASES)} cases -> HitRate@3={hit_rate_3*100:.1f}%, "
        f"MRR={mrr:.3f}, EscPrecision={esc_precision*100:.1f}%, "
        f"UncitedAnswers={(1.0-citation_compliance)*100:.1f}%, "
        f"P95Latency={p95_lat:.2f}ms, PII_Redactions={total_pii}."
    )


if __name__ == "__main__":
    main()
