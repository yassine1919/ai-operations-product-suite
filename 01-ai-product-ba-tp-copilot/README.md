# 01 — TP Copilot: Enterprise Agent-Assist RAG Copilot

**Role Alignment:** AI Product Business Analyst  
**Domain:** Global BPO / Contact Center Operations (Multi-Tenant, Multilingual, High-Compliance)  
**Target Stack:** Genesys Cloud CX / Avaya + Salesforce Service Cloud / Zendesk + Hybrid RAG + Guardrails  

---

## 1. Executive Summary

### Problem Statement
Frontline Tier-1 support agents in high-volume BPO environments face severe cognitive load during live interactions. Resolving a single customer inquiry often requires toggling across fragmented Confluence spaces, PDF Standard Operating Procedures (SOPs), legacy ticketing histories, and client policy updates—all while adhering to strict 80/20 Service Level Agreements (SLAs) and Average Handle Time (AHT) targets. Manual searching inflates hold times, increases After-Call Work (ACW), and drives inconsistent Quality Assurance (QA) outcomes.

### Proposed Solution
**TP Copilot** is a multi-tenant, real-time **Agent-Assist RAG (Retrieval-Augmented Generation) Copilot** embedded directly inside the CCaaS/CRM workspace (Genesys/Avaya + Salesforce/Zendesk). Rather than acting as an autonomous customer-facing bot, TP Copilot operates under a **Human-in-the-Loop (HITL)** model:
- **Proactive Context Injection:** Streams live transcript turns and CRM case metadata to detect intent and surface cited, tenant-isolated policy snippets in under 800ms.
- **Action Execution & Wrap-Up Automation:** Generates structured call/chat summaries, recommends disposition codes, and pre-populates CRM fields for one-click agent approval.
- **Compliance by Design:** Enforces real-time PII/PCI-DSS redaction, strict multi-tenant data isolation, and EU AI Act governance guardrails.

---

## 2. Quantified Target KPIs

| Metric | Baseline (Pre-Copilot) | Target (Post-Rollout) | Measurement Scope |
| :--- | :--- | :--- | :--- |
| **Average Handle Time (AHT)** | 420s (7.0 min) | **357s (-15%)** | Blended voice & chat across pilot queues |
| **After-Call Work (ACW)** | 75s | **45s (-40%)** | Automated wrap-up summary & CRM tagging |
| **First Contact Resolution (FCR)** | 72.0% | **77.8% (+8% relative)** | 7-day repeat-contact window |
| **QA Audit Pass Rate** | 88.5% | **>= 94.0%** | Policy adherence & citation accuracy |
| **End-to-End Retrieval + Draft Latency (P95)** | N/A | **< 800ms** | Stream event to Agent UI card render |
| **Hallucination / Unsupported Claim Rate** | N/A | **< 0.5%** | Evaluated via Ragas Faithfulness + QA sampling |

---

## 3. Architecture Summary

1. **Ingestion & Knowledge Sync:** Connectors pull Confluence pages, PDF SOPs, and resolved CRM tickets, applying structure-aware chunking and tagging every chunk with `tenant_id`, `lob`, `language`, and `effective_date`.
2. **Hybrid Retrieval & Reranking:** Combines dense vector embeddings with sparse BM25 lexical search (Reciprocal Rank Fusion) under mandatory pre-filter `tenant_id` isolation, followed by cross-encoder reranking.
3. **Orchestrator & Guardrails:** Routes intent/tagging to low-latency models and grounded synthesis to citation-enforced LLMs, wrapped in input prompt-injection filters, PII/PCI masking, and groundedness checks.
4. **Agent UI & CRM Integration:** Renders top-3 cited policy cards, next-best-action prompts, and one-click CRM wrap-up payloads inside Salesforce/Zendesk.

---

## 4. Artifact Navigation

| Document | Purpose | Link |
| :--- | :--- | :--- |
| **BRD / PRD** | Stakeholder matrix, KPI baselines vs. targets, personas, functional & non-functional requirements, risks & mitigations. | [docs/brd-prd.md](./docs/brd-prd.md) |
| **RAG Architecture** | Ingestion connectors, chunking, hybrid search + cross-encoder reranking, LLM routing, guardrails, multi-tenancy. | [docs/rag-architecture.md](./docs/rag-architecture.md) |
| **Jira Epics & Stories** | MoSCoW-prioritized MVP & Phase 2 backlog with Gherkin (`Given/When/Then`) acceptance criteria. | [docs/jira-epics-stories.md](./docs/jira-epics-stories.md) |
| **Evaluation Metrics & UAT** | Offline retrieval/Ragas metrics, online KPIs, and 20-agent / 2-week UAT pilot plan with QA sign-off gates. | [docs/evaluation-metrics.md](./docs/evaluation-metrics.md) |
| **EU AI Act Governance** | Risk classification, workplace emotion/scoring boundaries, bias auditing, HITL override, data lineage & logging. | [docs/eu-ai-act-governance.md](./docs/eu-ai-act-governance.md) |
| **System Architecture Diagram** | End-to-end Mermaid flowchart from CCaaS stream to Agent UI & CRM integration. | [diagrams/architecture.mmd](./diagrams/architecture.mmd) |
| **Workflow Orchestration (`app/`)** | Runnable Python stdlib prototype (40 SOPs, BM25, PII redaction, Solution A/B, HITL escalation). | [app/RUN_EVIDENCE.md](./app/RUN_EVIDENCE.md) |
| **Orchestration Dashboard Capture** | Visual capture of the 30-case evaluation & workflow routing dashboard. | [screenshots/dashboard.svg](./screenshots/dashboard.svg) |

---

## 5. Orchestration Prototype Capture

![TP Copilot Orchestration Dashboard](./screenshots/dashboard.svg)
