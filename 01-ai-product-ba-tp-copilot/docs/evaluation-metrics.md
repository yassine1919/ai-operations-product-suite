# Evaluation Metrics & UAT Plan: TP Copilot

**Purpose:** Define offline RAG benchmarks, online production KPIs, and the 2-week User Acceptance Testing (UAT) gate before general availability.

---

## 1. Offline Evaluation (Pre-Deployment Golden Dataset)

A synthetic, QA-curated **Golden Evaluation Set** (300 multi-turn transcripts + ground-truth SOP citations across 3 languages: EN, PT, FR) is executed on every prompt, chunking, or model change in CI/CD.

### Retrieval Metrics
| Metric | Definition | Release Gate |
| :--- | :--- | :--- |
| **Hit Rate @ 3** | % of queries where the ground-truth SOP chunk appears in the top-3 reranked results. | **>= 92.0%** |
| **MRR @ 5 (Mean Reciprocal Rank)** | Average reciprocal rank of the first relevant chunk (`1/rank`). | **>= 0.82** |
| **NDCG @ 5** | Normalized Discounted Cumulative Gain accounting for multi-chunk relevance ordering. | **>= 0.85** |

### Generation Metrics (Ragas Framework)
| Metric | Definition | Release Gate |
| :--- | :--- | :--- |
| **Faithfulness** | Fraction of claims in the generated response directly entailed by the retrieved context. | **>= 0.96** (Hallucination < 0.5% on critical policy rules) |
| **Answer Relevance** | Semantic alignment of the generated card with the customer's actual question. | **>= 0.90** |
| **Context Precision** | Signal-to-noise ratio of the top-3 chunks passed to the LLM. | **>= 0.88** |

---

## 2. Online Production Metrics (Telemetry & Business Impact)

| Category | Metric | Target | Collection Mechanism |
| :--- | :--- | :--- | :--- |
| **Operational Efficiency** | **AHT Delta** | **-15%** (420s -> 357s) | CCaaS interaction timestamps |
| **Operational Efficiency** | **ACW Delta** | **-40%** (75s -> 45s) | CCaaS wrap-up state duration |
| **Resolution Quality** | **FCR (7-Day)** | **+8% relative** (72.0% -> 77.8%) | CRM repeat-contact clustering |
| **Customer Experience** | **CSAT / NPS** | **+3.5 pts CSAT** / non-degrading NPS | Post-call/chat survey |
| **Agent Trust** | **Thumbs Up / Down Ratio** | **>= 85% positive** | Agent UI feedback widget |
| **Agent Trust** | **Wrap-Up Acceptance Rate** | **>= 75% saved with <= 20% edit** | Diff between draft & saved CRM note |
| **System Performance** | **E2E Latency (P95)** | **< 800ms** | OpenTelemetry span (STT event -> UI render) |

---

## 3. User Acceptance Testing (UAT) & Pilot Plan

### Pilot Design
- **Cohort:** **20 Tier-1 Agents** (balanced mix of tenured >= 12 months and new-hire < 3 months) + **2 Team Leads** + **2 QA Auditors**.
- **Control Group:** 20 matched agents on the same queue/shift operating without TP Copilot (A/B comparison).
- **Duration:** **2 Weeks (10 business days)**.

### Cadence & Feedback Loops
1. **Days 1–3 (Shadow & Calibration):** Copilot runs in live workspace; daily 20-minute huddle with Product BA, QA, and pilot agents to log false positives, latency spikes, and missing SOPs.
2. **Days 4–7 (Iterative Tuning):** Knowledge Managers patch top-10 flagged SOPs; engineering tunes reranker threshold (`0.65`) and prompt brevity.
3. **Days 8–10 (Steady-State Measurement):** Freeze configuration and measure clean A/B deltas on AHT, ACW, FCR, QA score, and agent sentiment.

### UAT Exit Criteria & Sign-Off Gates
All four gates must pass before Phase 1 production rollout:
1. **QA Sign-Off:** Zero critical policy hallucinations in 200 sampled pilot interactions; QA audit pass rate >= 94.0%.
2. **InfoSec / DPO Sign-Off:** 100% PII/PCI redaction verified across sampled logs; zero cross-tenant retrieval events.
3. **Engineering Sign-Off:** P95 latency < 800ms sustained under peak-hour load; uptime >= 99.9%.
4. **Operations Sign-Off:** Pilot cohort achieves >= 10% AHT reduction (trending toward 15%) and >= 80% agent satisfaction score.
