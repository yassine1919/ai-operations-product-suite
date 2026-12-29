# Agile Delivery Backlog: Jira Epics & User Stories

**Framework:** Scrum / Kanban Hybrid (2-Week Sprints)  
**Prioritization:** MoSCoW (`Must Have` = Day-1 MVP | `Should/Could Have` = Phase 2)  

---

## Epic 1: Real-Time Knowledge Retrieval & Context Injection (Day-1 MVP)

**Goal:** Automatically detect customer intent from live CCaaS streams and surface cited, tenant-isolated policy cards in the Agent UI under 800ms.

### Story 1.1 — Proactive Cited SOP Card Injection
- **MoSCoW:** **Must Have** (MVP)
- **User Story:** As a **Tier-1 Support Agent**, I want TP Copilot to automatically display the top-3 relevant SOP snippets with source links as the customer speaks, so that I do not have to search Confluence while keeping the customer on hold.
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: Proactive Cited SOP Retrieval
    Scenario: Agent receives a verified policy card on intent detection
      Given an active voice or chat session for tenant "client_alpha_eu"
      And the PII redaction gateway has masked any card numbers or personal IDs
      When the customer states a policy inquiry matching intent "refund_eligibility"
      Then the orchestrator queries only the "client_alpha_eu" approved knowledge index
      And the Agent UI renders up to 3 policy cards with inline "[doc_id]" citations within 800ms P95
      And each card displays the SOP title and last-verified date.

    Scenario: Low-confidence retrieval suppresses hallucination
      Given an active session for tenant "client_alpha_eu"
      When the cross-encoder reranker returns a maximum relevance score below 0.65
      Then the LLM synthesis step is skipped
      And the Agent UI displays "No verified policy match found — escalate or search KB manually".
  ```

### Story 1.2 — Pre-Inference PII & PCI-DSS Redaction
- **MoSCoW:** **Must Have** (MVP)
- **User Story:** As an **InfoSec / DPO Officer**, I want all payment card numbers, CVVs, IBANs, passwords, and national IDs masked before any transcript text reaches the embedding model or LLM, so that we maintain PCI-DSS and GDPR compliance.
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: Pre-Inference PII and PCI Redaction
    Scenario: Payment card data in live transcript is masked
      Given a live transcript turn containing a 16-digit PAN or 3-digit CVV
      When the turn passes through the Redaction Gateway
      Then the PAN and CVV are replaced with "<REDACTED_PCI>" tokens
      And the raw unmasked string is never written to application logs, Redis memory, or LLM API payloads.
  ```

### Story 1.3 — Agent Card Feedback Capture
- **MoSCoW:** **Should Have** (MVP+)
- **User Story:** As a **Tier-1 Support Agent**, I want to click Thumbs Up or Thumbs Down (with a quick reason tag) on any Copilot card, so that Knowledge Managers can fix outdated or inaccurate SOPs.
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: Inline Agent Feedback
    Scenario: Agent flags an outdated SOP card
      Given a rendered Copilot policy card in the Agent UI
      When the agent clicks "Thumbs Down" and selects reason "Outdated SOP"
      Then the feedback event is logged with session_id, doc_id, tenant_id, and timestamp
      And the event does not block or delay the agent's active call controls.
  ```

---

## Epic 2: Automated Wrap-Up & CRM Auto-Population (Day-1 MVP)

**Goal:** Cut After-Call Work (ACW) by 40% through structured call summarization and draft CRM field population with mandatory Human-in-the-Loop confirmation.

### Story 2.1 — Structured Call Summary Generation
- **MoSCoW:** **Must Have** (MVP)
- **User Story:** As a **Tier-1 Support Agent**, I want TP Copilot to draft a structured wrap-up note (Issue, Action Taken, Resolution, Next Step) as soon as the interaction ends, so that I can complete ACW in under 45 seconds.
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: Automated Wrap-Up Summary
    Scenario: Call ends and draft summary is generated
      Given a completed interaction with at least 3 redacted transcript turns
      When the CCaaS emits the "INTERACTION_ENDED" event
      Then TP Copilot generates a structured 4-part summary within 2.0 seconds
      And pre-fills the CRM Wrap-Up Note field in "Draft" state.
  ```

### Story 2.2 — Disposition Code Recommendation & HITL Save
- **MoSCoW:** **Must Have** (MVP)
- **User Story:** As a **QA Specialist**, I want TP Copilot to suggest primary and secondary CRM disposition codes while requiring the agent to review and click "Confirm & Save", so that ticket categorization accuracy improves without blind automation.
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: HITL Disposition Tagging
    Scenario: Agent reviews and confirms suggested disposition
      Given a draft CRM wrap-up panel with predicted "Primary_Disposition" and "Secondary_Disposition"
      When the agent edits or accepts the values and clicks "Confirm & Save"
      Then the CRM commits the ticket record with audit metadata "copilot_assisted=true"
      And the system never auto-commits a CRM record without explicit agent confirmation.
  ```

---

## Epic 3: Supervisor Analytics & Feedback Loop Dashboard (Phase 2)

**Goal:** Give Team Leads and Knowledge Managers real-time visibility into knowledge gaps, retrieval confidence, and operational KPIs without enabling punitive automated worker scoring.

### Story 3.1 — Knowledge-Gap & Downvote Clustering
- **MoSCoW:** **Could Have** (Phase 2)
- **User Story:** As an **Operations Supervisor**, I want a dashboard showing the top customer intents with low retrieval confidence (< 0.65) or high agent downvote rates, so that I can escalate missing SOPs to the client knowledge team.
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: Knowledge Gap Analytics
    Scenario: Supervisor inspects weekly knowledge gaps
      Given aggregated anonymized telemetry for tenant "client_alpha_eu" over the last 7 days
      When the supervisor opens the Knowledge Gap view
      Then the dashboard displays intents ranked by "Low-Confidence Rate" and "Outdated SOP Flags"
      And individual agent identities are aggregated at pod/queue level to prevent punitive scoring.
  ```

### Story 3.2 — Copilot Adoption vs. AHT/FCR Impact View
- **MoSCoW:** **Could Have** (Phase 2)
- **User Story:** As a **Client Success Lead**, I want to compare AHT, ACW, and FCR between Copilot-assisted interactions and unassisted baseline interactions per queue, so that I can validate ROI during Quarterly Business Reviews (QBRs).
- **Gherkin Acceptance Criteria:**
  ```gherkin
  Feature: Operational ROI Reporting
    Scenario: QBR metric comparison by queue
      Given 30 days of production interaction logs linked to CRM resolution outcomes
      When the Client Success Lead filters by queue and date range
      Then the report displays AHT, ACW, FCR, and QA pass-rate deltas with sample sizes (N) shown.
  ```
