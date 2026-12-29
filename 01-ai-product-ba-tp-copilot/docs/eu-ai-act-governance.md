# EU AI Act & Responsible AI Governance: TP Copilot

**Regulatory Reference:** Regulation (EU) 2024/1689 (EU AI Act) & GDPR (Regulation (EU) 2016/679)  
**Scope:** Multi-Tenant BPO Agent-Assist Copilot deployed in EU Operations  

---

## 1. Risk Classification & Regulatory Boundaries

### Core MVP Classification: **Limited / Minimal Risk (Internal Decision-Support)**
- **Knowledge Retrieval & Wrap-Up Summarization:** Because TP Copilot retrieves approved internal SOPs and drafts notes strictly for a human agent (never interacting autonomously with customers or making binding decisions on natural persons), the core RAG assistant falls outside Annex III High-Risk categories.
- **Transparency Obligation (Article 50):** Internal agents are explicitly informed via UI labeling (`"AI-Assisted Draft — Verify Against Source"`) that summaries and suggestions are AI-generated, and every claim links to the authoritative SOP.

### Critical Boundary: Avoiding **Prohibited** & **High-Risk** Triggers
Under the EU AI Act, two BPO-adjacent features carry strict legal boundaries:
1. **Prohibited Practice — Workplace Emotion Recognition (Article 5(1)(f)):** Inferring emotions of natural persons in the workplace is **prohibited** (except for medical or safety reasons). **Control:** TP Copilot explicitly disables voice/text emotion or sentiment scoring on agent speech and never infers agent emotional state.
2. **High-Risk AI — Employment & Worker Evaluation (Annex III, Section 4(b)):** AI systems used to evaluate the performance and behavior of workers (e.g., automated punitive QA scoring or agent ranking) are classified as **High-Risk**. **Control:** TP Copilot is architected strictly as an **agent-assist productivity tool**. Supervisor dashboards (Phase 2) aggregate knowledge gaps at queue/intent level and are prohibited from automated individual performance scoring or disciplinary triggers.

---

## 2. High-Risk Safeguards Framework (If Annex III Scope Is Activated)

Should a future client-specific module require High-Risk classification (e.g., credit/financial eligibility triage or regulated QA decision-support), the following Articles 9–15 controls are built into the platform baseline:

| EU AI Act Requirement | Technical & Operational Control in TP Copilot |
| :--- | :--- |
| **Risk Management System (Art. 9)** | Continuous risk register covering hallucination, stale SOPs, PII leakage, and automation bias; pre-release Ragas gates. |
| **Data Governance (Art. 10)** | Strict `tenant_id` partitioning; curated, version-controlled SOPs (`doc_status=approved`); PII/PCI redaction prior to storage. |
| **Technical Documentation (Art. 11)** | Maintained via [brd-prd.md](./brd-prd.md), [rag-architecture.md](./rag-architecture.md), and model cards per client deployment. |
| **Record-Keeping & Logging (Art. 12)** | Immutable, tamper-evident audit logs recording `session_id`, `tenant_id`, retrieved `doc_ids`, reranker scores, prompt template version, and agent edit/confirm action (retained per client DPA, no raw PCI/PII). |
| **Transparency & Instructions (Art. 13)** | Clear UI provenance badges (`[doc_id]`, `effective_date`), confidence thresholds, and documented intended-use boundaries. |
| **Human Oversight (Art. 14)** | Mandatory **Human-in-the-Loop (HITL)** design: agents can dismiss, edit, or override any suggestion; CRM writes require explicit **Confirm & Save**. |
| **Accuracy, Robustness & Security (Art. 15)** | Hybrid search + cross-encoder threshold (`>= 0.65`) suppressing low-confidence answers; prompt-injection delimiters; ZDR VPC inference. |

---

## 3. Bias & Fairness Auditing, Data Lineage, and Right to Explanation

- **Bias & Multilingual Fairness Auditing:** Offline evaluation datasets stratify Hit Rate@3 and Faithfulness across supported languages (EN, PT, FR, ES, AR) and regional accents (STT word-error-rate sensitivity) to ensure non-English queues receive equivalent retrieval quality.
- **End-to-End Data Lineage:** Every surfaced answer is traceable from `UI Card -> LLM Generation -> Reranked Chunk IDs -> Source Document Version & Ingestion Timestamp`.
- **Right to Explanation:** If an agent or QA auditor challenges a Copilot recommendation, the audit log reconstructs the exact redacted context window and cited SOP clauses that produced the output.
