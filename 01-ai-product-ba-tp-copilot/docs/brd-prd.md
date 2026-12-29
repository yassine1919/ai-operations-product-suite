# Business & Product Requirements Document (BRD / PRD): TP Copilot

**Document ID:** PRD-TP-COPILOT-001  
**Status:** Approved for MVP Build  
**Target Environment:** Multi-Tenant BPO Contact Center (Genesys Cloud CX / Avaya + Salesforce Service Cloud / Zendesk)  

---

## 1. Stakeholder Matrix

| Stakeholder Group | Role in Program | Core Needs & Pain Points | Success Criteria |
| :--- | :--- | :--- | :--- |
| **Tier-1 Support Agents** | Primary End Users | Reduce tab-switching across Confluence/PDFs; eliminate manual wrap-up typing under AHT pressure. | < 800ms card render; one-click CRM wrap-up; >= 80% agent satisfaction. |
| **Team Leads / Supervisors** | Operational Oversight | Spot emerging policy confusion during shifts; coach agents without micromanaging. | Real-time knowledge-gap alerts; zero punitive automated scoring. |
| **Quality Assurance (QA)** | Compliance & Calibration | Prevent hallucinated policy advice; ensure consistent disposition tagging and PII redaction. | Hallucination rate < 0.5%; QA pass rate >= 94.0%. |
| **Client Success / Account Leads** | BPO Client Governance | Meet contractual 80/20 SLAs, FCR, and CSAT targets across multiple client tenants. | AHT -15%, FCR +8% relative, CSAT +3.5 pts. |
| **IT / InfoSec & DPO** | Security & Compliance | Strict tenant isolation, zero PII/PCI leakage to external LLMs, SOC2/ISO27001 & GDPR compliance. | Zero cross-tenant leakage; 100% PII/PCI redaction pre-inference. |

---

## 2. Business Objectives & Quantified KPIs

### Objectives
1. **Compress Handle Time & After-Call Work:** Eliminate manual KB searches and free-text wrap-up typing.
2. **Standardize Policy Accuracy:** Ground every agent response in the latest approved client SOP with clickable source citations.
3. **Protect Multi-Tenant Trust:** Guarantee cryptographic and logical isolation between BPO client accounts.

### Baseline vs. Target Matrix (Synthetic Operational Benchmark)

| KPI | Current Baseline | MVP Target (Month 3) | Stretch Target (Month 6) | Guardrail / Constraint |
| :--- | :--- | :--- | :--- | :--- |
| **AHT (Blended)** | 420s | 357s (-15%) | 336s (-20%) | Must not degrade FCR or CSAT |
| **ACW (Wrap-Up)** | 75s | 45s (-40%) | 35s (-53%) | Agent must review & confirm before save |
| **FCR (7-Day)** | 72.0% | 77.8% (+8% rel.) | 80.0% (+11% rel.) | Tracked per intent category |
| **CSAT** | 81.0% | 84.5% (+3.5 pts) | 86.0% (+5.0 pts) | Measured on post-interaction survey |
| **QA Audit Score** | 88.5% | 94.0% (+5.5 pts) | 96.0% (+7.5 pts) | Mandatory citation verification |
| **Hallucination Rate** | N/A | < 0.5% | < 0.2% | Audited weekly on 5% random sample |

---

## 3. User Personas

### Persona A: Tier-1 Support Agent ("Sofia")
- **Profile:** Handles 45–60 omnichannel interactions/day (voice + chat) in English and Portuguese across billing, account verification, and policy disputes.
- **Pain Points:** Client SOPs update weekly in Confluence; missing a subtle regional exception causes a QA markdown; typing wrap-up notes delays the next queued call.
- **Job-to-be-Done:** *"When a customer asks a complex policy question, show me the exact verified rule and next step immediately, and draft my ticket notes so I can focus on empathy."*

### Persona B: Operations Supervisor ("Marco")
- **Profile:** Manages a pod of 18 agents on a high-compliance client queue with an 80/20 SLA.
- **Pain Points:** Discovers broken KB articles or repeat-contact spikes only at end-of-week QA reviews.
- **Job-to-be-Done:** *"Show me which intents have high copilot downvote rates or missing KB coverage so I can escalate documentation fixes before SLA/CSAT drops."*

---

## 4. Functional Requirements (FR)

| ID | Requirement | Description | Priority |
| :--- | :--- | :--- | :--- |
| **FR-01** | **Proactive Contextual Retrieval** | Ingest live CCaaS transcript turns (voice STT or chat) + CRM case attributes (`tenant_id`, `queue`, `language`) to retrieve top-3 cited SOP chunks automatically without manual agent querying. | Must Have |
| **FR-02** | **Real-Time Intent Detection** | Classify customer intent into client-specific taxonomy (e.g., `billing_dispute`, `kyc_verification`, `refund_eligibility`) within 150ms to filter retrieval scope and trigger workflow checklists. | Must Have |
| **FR-03** | **Live Transcription Summarization** | Maintain a rolling summary during the call and generate a structured ACW note (Issue, Action Taken, Resolution, Next Step) within 2 seconds of call/chat end. | Must Have |
| **FR-04** | **Auto-Ticket Tagging & CRM Pre-Fill** | Predict primary/secondary disposition codes and populate Salesforce/Zendesk fields in draft mode; agent must click **Confirm & Save** (HITL). | Must Have |
| **FR-05** | **Inline Citation & Conflict Highlighting** | Every generated suggestion must link to exact `document_title`, `section`, and `last_updated` timestamp. Surface a warning if multiple SOPs conflict. | Must Have |
| **FR-06** | **Agent Feedback Capture** | Provide one-click Thumbs Up / Thumbs Down with optional reason codes (`Outdated SOP`, `Wrong Intent`, `Hallucination`) on every card. | Should Have |
| **FR-07** | **Supervisor Knowledge-Gap Dashboard** | Aggregate anonymized query clusters with low retrieval confidence or high downvote rates for Team Leads and Knowledge Managers. | Could Have (Phase 2) |

---

## 5. Non-Functional Requirements (NFR)

| Category | Requirement | Target / Standard |
| :--- | :--- | :--- |
| **Latency** | End-to-end proactive card render (STT/chat event -> retrieval -> UI) | **P95 < 800ms** (Retrieval <= 250ms; TTFT <= 350ms; UI <= 200ms) |
| **Availability** | Service uptime during 24/7 global BPO operations | **99.9% SLA** with graceful degradation (fallback to keyword search if LLM times out) |
| **Security & Compliance** | Information security & audit readiness | **SOC 2 Type II**, **ISO/IEC 27001**, **PCI-DSS** (no cardholder data in logs/prompts) |
| **Privacy & Data Masking** | GDPR & PII protection | Real-time regex + NER redaction (names, emails, IBANs, SSNs, PANs, CVVs, passwords) **before** embedding or LLM inference |
| **Multi-Tenancy** | Data & model isolation | Hard `tenant_id` partitioning at vector index/namespace level; zero cross-tenant training |
| **Scalability** | Concurrent active agent seats | Support **2,500+ concurrent seats** per region with horizontal autoscaling |

---

## 6. Assumptions & Risks

### Key Assumptions
1. Client CCaaS (Genesys/Avaya) provides real-time streaming transcripts via WebSocket/AudioHook with < 300ms STT lag.
2. Client Knowledge Bases have designated owners responsible for archiving deprecated SOPs.
3. All LLM inference runs inside VPC-isolated or zero-data-retention (ZDR) enterprise endpoints.

### Risk Register & Mitigations

| Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- |
| **Outdated SOPs cause wrong agent advice** | High | High | Enforce `effective_date` & `doc_status=approved` metadata filters; nightly incremental sync; display "Last Verified" badge on every card. |
| **Latency spikes breach 800ms during peak volume** | Medium | High | Semantic caching for top-500 frequent intents; small fast model for intent/tagging; circuit-breaker fallback to BM25 snippets. |
| **PII/PCI leakage into LLM prompts or logs** | Low | Critical | Inline Presidio/regex redaction gateway before orchestrator; strict PCI-DSS pause/masking on payment fields; immutable audit logs. |
| **Agent over-reliance (automation bias)** | Medium | Medium | Require explicit agent confirmation before CRM save; include "Verify against source" UI cue; sample-check citations in QA. |
