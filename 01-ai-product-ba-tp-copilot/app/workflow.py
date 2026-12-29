"""Workflow orchestration prototype with generic adapters, HITL access gates, and escalation lifecycle."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from retrieval import BM25Retriever, redact_pii, tokenize


class KnowledgeAdapter:
    """Adapter for structured SOPs, prompt library, and resolved past escalations."""

    def __init__(self, kb_path: Path) -> None:
        data = json.loads(kb_path.read_text(encoding="utf-8"))
        self.sops = data["sops"]
        self.prompt_library = {p["category"]: p for p in data["prompt_library"]}
        self.past_escalations = data["past_escalations"]
        self.retriever = BM25Retriever(self.sops)


class ScreenshotOCRAdapter:
    """Simulated OCR adapter for systems without direct API access."""

    @staticmethod
    def extract_text(attachment_hint: str) -> str:
        if not attachment_hint:
            return ""
        return f" [OCR_EXTRACTED: {attachment_hint}]"


class ChannelAdapter:
    """Simulated team-channel escalation queue with completeness checks & learning loop."""

    def __init__(self) -> None:
        self.queue = []
        self.learning_candidates = []

    def prepare_and_send(self, payload: dict) -> dict:
        required = ("case_id", "category", "redacted_summary", "attempted_solutions")
        missing = [k for k in required if not payload.get(k)]
        if missing:
            return {"status": "BLOCKED_INCOMPLETE", "missing": missing}

        ticket = {
            "escalation_id": f"ESC_Q_{len(self.queue) + 1:03d}",
            "status": "QUEUED_FOR_SME",
            "payload": payload,
        }
        self.queue.append(ticket)
        self.learning_candidates.append({
            "case_id": payload["case_id"],
            "category": payload["category"],
            "topic": payload["redacted_summary"][:90],
        })
        return ticket


class CopilotOrchestrator:
    """Orchestrates intake -> redaction -> past-case check -> BM25 -> Solution A/B -> escalation."""

    def __init__(self, kb_path: Path, audit_log_path: Path) -> None:
        self.kb = KnowledgeAdapter(kb_path)
        self.ocr = ScreenshotOCRAdapter()
        self.channel = ChannelAdapter()
        self.audit_log_path = audit_log_path

    def _classify_category(self, text: str, top_sops: list) -> str:
        if top_sops and top_sops[0]["score"] > 0:
            return top_sops[0]["sop"]["category"]
        return "GENERAL_UNCLASSIFIED"

    def _find_similar_past_escalation(self, query_tokens: set, category: str) -> dict:
        for esc in self.kb.past_escalations:
            if esc["category"] != category:
                continue
            esc_tokens = set(tokenize(esc["summary"]))
            overlap = len(query_tokens & esc_tokens)
            if overlap >= 3:
                return esc
        return {}

    def _log_step(self, record: dict) -> None:
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.audit_log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def process_case(self, case: dict) -> dict:
        t0 = time.perf_counter()
        case_id = case["case_id"]
        raw_text = case["query"] + self.ocr.extract_text(case.get("screenshot_ocr_hint", ""))
        clean_text, pii_count = redact_pii(raw_text)
        agent_role = case.get("agent_role", "T1_AGENT")
        solution_a_failed = bool(case.get("solution_a_failed", False))

        # 1. Retrieve top-3 SOPs via BM25
        results = self.kb.retriever.search(clean_text, top_k=3)
        top_score = results[0]["score"] if results else 0.0
        top_sop = results[0]["sop"] if results else {}
        tier = self.kb.retriever.confidence_tier(top_score)
        category = self._classify_category(clean_text, results)

        # 2. Check similar past escalations before creating a duplicate escalation
        past_match = self._find_similar_past_escalation(set(tokenize(clean_text)), category)

        action = ""
        response_text = ""
        citations = []
        prompt_id = None
        escalation_ticket = None

        if past_match and tier != "HIGH":
            action = "REUSE_PAST_ESCALATION"
            response_text = f"Proven past resolution ({past_match['esc_id']}): {past_match['proven_solution']}"
            citations = [past_match["esc_id"]]
        elif tier == "HIGH":
            # Access-level gate (HITL by role)
            if top_sop["access_level"] == "SUPERVISOR" and agent_role != "SUPERVISOR":
                action = "ESCALATE_CHANNEL"
                escalation_ticket = self.channel.prepare_and_send({
                    "case_id": case_id,
                    "category": category,
                    "redacted_summary": clean_text,
                    "attempted_solutions": ["ACCESS_GATE_SUPERVISOR_REQUIRED"],
                    "candidate_sop": top_sop["sop_id"],
                })
                response_text = f"Supervisor access required for [{top_sop['sop_id']}]. Escalated to channel queue."
                citations = [top_sop["sop_id"]]
            else:
                action = "ANSWER_SOLUTION_B" if solution_a_failed else "ANSWER_SOLUTION_A"
                sol = top_sop["solution_b"] if solution_a_failed else top_sop["solution_a"]
                response_text = f"{sol} [{top_sop['sop_id']}]"
                citations = [top_sop["sop_id"]]
        elif tier == "MEDIUM":
            prompt = self.kb.prompt_library.get(category)
            prompt_id = prompt["prompt_id"] if prompt else "PRM-01"
            action = "SUGGEST_PROMPT_WITH_CANDIDATES"
            cites = [r["sop"]["sop_id"] for r in results if r["score"] > 0][:2]
            citations = cites if cites else [top_sop["sop_id"]]
            response_text = (
                f"Use prompt {prompt_id} and verify against candidate SOPs: {', '.join(citations)}."
            )
        else:
            action = "ESCALATE_CHANNEL"
            escalation_ticket = self.channel.prepare_and_send({
                "case_id": case_id,
                "category": category,
                "redacted_summary": clean_text,
                "attempted_solutions": ["BM25_LOW_CONFIDENCE_NO_MATCH"],
            })
            response_text = "Low retrieval confidence (< 1.15). Escalated to SME channel queue."

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        audit_record = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "case_id": case_id,
            "agent_role": agent_role,
            "pii_redactions": pii_count,
            "category": category,
            "top_score": top_score,
            "confidence_tier": tier,
            "action": action,
            "citations": citations,
            "prompt_id": prompt_id,
            "escalation_id": escalation_ticket["escalation_id"] if escalation_ticket else None,
            "latency_ms": latency_ms,
        }
        self._log_step(audit_record)

        return {
            **audit_record,
            "top_3_sops": [r["sop"]["sop_id"] for r in results],
            "response_text": response_text,
        }
