# Run Evidence: TP Copilot Orchestration Prototype

**Seed:** `42` (deterministic) | **Runtime:** Python 3.9.7 (standard library only)

---

## 1. Exact Commands Executed

Executed from `01-ai-product-ba-tp-copilot/`:

```powershell
python app/evaluate.py
python app/report.py
```

Both commands exited with code `0` on Windows.

---

## 2. Dataset & Artifact Summary

| Artifact | Count | Notes |
| :--- | :--- | :--- |
| `app/knowledge_base.json` | **40 SOPs** | 8 generic ads-support categories + 6 prompt templates + 4 past escalations |
| Test Cases Evaluated | **30 cases** | 26 with ground-truth SOPs + 4 out-of-scope escalation cases |
| `app/artifacts/audit_log.jsonl` | **30 events** | Full JSONL step-level audit trail |

---

## 3. Observed Console Output

```text
=== TP COPILOT ORCHESTRATION — EVALUATION REPORT ===
Test Cases               : 30 (26 with ground-truth SOP)
Hit Rate @ 3             : 100.00%
MRR                      : 1.0000
Escalation Precision     : 100.00% (3 escalated)
Citation Compliance      : 100.00% (Uncited: 0.00%)
Latency (Mean / P95)     : 0.452 ms / 0.485 ms
PII Redactions           : 4
```

---

## 4. Honest Limitations

1. **Synthetic Keyword Alignment:** `HitRate@3 = 100%` and `MRR = 1.000` reflect clean, synthetic test queries evaluated against a 40-SOP corpus; real-world contact-center transcripts include speech-to-text noise and paraphrase ambiguity that require dense embeddings + cross-encoder reranking (as specified in `docs/rag-architecture.md`).
2. **Simulated Adapters:** `KnowledgeAdapter`, `ScreenshotOCRAdapter`, and `ChannelAdapter` are local Python simulations with zero external API calls.
3. **Remaining Errors:** None (`0` errors on execution).
