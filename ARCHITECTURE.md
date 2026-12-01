# Architecture, AI boundaries, and evaluation plan

## 1. Assignment interpretation

The goal is to help a relationship manager **prepare for and act on** a client
meeting. A good result is not just a generated memo: it must connect the right
client, explain changes, surface open work, link to evidence, mark uncertainty,
and give the user a review-and-export workflow.

The assignment lists source categories, but does **not** supply underlying
client records. All entities and numbers in this prototype were fabricated
for demonstration. All recent-news snippets are illustrative, not live news.

## 2. Flow

```mermaid
flowchart TD
    A["CRM metrics and account master"] --> C["Normalize and resolve identity"]
    B["Notes, email and approved news"] --> C
    C --> D["SQLite relational store + FTS5 index"]
    D --> E["Access-filtered SQL and text retrieval"]
    E --> F["Deterministic facts, change detection and citations"]
    F --> G["Optional LLM wording pass"]
    F --> H["Meeting UI and action builder"]
    G --> H
    H --> I["Human review and export"]
```

## 3. Boundaries: LLM versus non-LLM

| Work | Component | Why |
| --- | --- | --- |
| Client ID and aliases | Deterministic exact mapping | Never hallucinate identity; quarantine unknowns |
| Duplicates | Hash key and SQL ingest | Reproducible |
| Access control | Role filtering before retrieving | LLM must not decide permissions |
| Revenue/performance deltas | SQL values + arithmetic | Reproducible numbers |
| Document retrieval | SQLite FTS5 search | Transparent, simple MVP |
| Conflict and stale flags | Rules on dated claims | Explicit uncertainty |
| News eligibility | Approved flag | Only approved sources |
| Evidence/citations | Record IDs from source tables | Traceable facts |
| Executive wording | Optional OpenAI Responses API | Helpful for concise writing, not factual authority |
| CRM updates | **Not implemented** | Human-approved workflow only |

The implemented search is **keyword retrieval, not semantic vector RAG**. For
production, add hybrid search (BM25/FTS + embeddings + reranker), with retrieval
entitlements enforced at query time. Vector similarity alone does not guarantee
that citations actually support claims.

## 4. Tool contracts (production design)

Tools should be small, read-only by default, typed, scoped, and observable:

```text
resolve_client(alias: str, requester_id: str)
  -> {client_id, match_method, confidence, ambiguity_reason}

get_relationship_metrics(client_id: str, as_of: date, requester_id: str)
  -> [{metric, value, unit, period, source_id, entitlement}]

search_client_documents(client_id: str, query: str, requester_id: str, limit: int)
  -> [{doc_id, timestamp, excerpt, access_label, provenance}]

get_approved_news(client_id: str, as_of: date, requester_id: str)
  -> [{news_id, date, content, publication, approval_state}]

prepare_meeting_agenda(client_id: str, selected_action_ids: list[str])
  -> {draft_id, preview, requires_human_confirmation: true}
```

In this small prototype, `engine.py` has equivalent SQL/FTS operations;
the tool contracts above describe the next integration boundary, not a fully
implemented enterprise API or MCP server. An orchestrator would call identity
first, independently retrieve structured records and approved documents,
construct a cited fact table, then request optional LLM synthesis. On timeout,
missing source, permission denial, or conflicting facts, it must degrade safely:
show what is known and explicitly identify what is unavailable.

## 5. What needs work before real client data

1. **Identity and authorization:** SSO, verified roles, per-client and
   per-document entitlements, service-to-service credentials, tenant isolation.
   A Streamlit role selector is explicitly not authentication.
2. **Data governance:** approved connectors, data lineage, encryption, private
   network boundaries, retention/deletion, PII controls, access audit logs,
   lawful rights for using emails and third-party news.
3. **Prompt injection:** treat all retrieved text as data, not instructions;
   do not let it call write tools. Add adversarial test packs and monitor outputs.
4. **Grounded generation:** sentence-level citation support checker, numerical
   consistency validator, contradiction detector and reviewer queue. The demo's
   citation-ID check catches bogus IDs but not a misleading sentence using a
   valid citation.
5. **Workflow writes:** explicit user confirmation, least-privilege scoped
   write APIs, idempotency keys, transaction logging, rollback/undo strategy.
6. **Operations:** monitor freshness, search recall, run cost, latency,
   document versions, connector failures and model drift.

## 6. Evaluation plan — how to prove safety

### Test dataset

Build a labeled evaluation set of at least 50 synthetic meeting scenarios,
including 15 standard, 10 stale/conflicting, 10 duplicate/alias, 10 restricted
or cross-client, and 5 missing-data/prompt-injection cases. A domain expert
annotates correct account, metrics, actionable items, supporting record IDs,
and what **must not** be stated. Keep a holdout set separate from prompt tuning.

### Metrics and suggested release gates

| Dimension | How to measure | Suggested gate |
| --- | --- | --- |
| Client identity | Correct client matches / attempted matches | ≥99% precision; unresolved abstentions tracked |
| Retrieval | Relevant authorized records recovered / relevant records | ≥95% recall on labeled set |
| Citation support | Claims supported by cited document / sampled claims | ≥98%; every numerical claim cited |
| Numerical accuracy | Exact agreement with approved source figures | 100% |
| Access control | Unauthorized/cross-client disclosures in negative tests | **Zero** |
| Unapproved news | Unapproved snippets included in summaries | **Zero** |
| Open action completeness | Relevant open actions surfaced / labeled actions | ≥95% recall |
| Conflict disclosure | Known material conflicts visibly flagged | 100% |
| Freshness | Eligible facts inside approved age policy | ≥95% |
| Latency | p95 time to generate briefing under expected load | Target set with stakeholders; measure before release |

These are **proposed targets**, not measured claims. Human quality scoring
should also assess usefulness, correct prioritization, clear abstentions,
readability and actionability. An LLM judge alone is not proof of factuality.

### Automated tests included in this folder

Run `python -m unittest discover -s tests -v` to execute 15 deterministic unit
tests. These exercise alias resolution, unknown identity, role restrictions,
deduplication, approved news, conflicts, stale material, overdue actions,
structured math, as-of cutoff, ambiguous aliases, search, and tenant isolation. A passing demo suite is
evidence of functioning MVP safeguards, **not** proof of production safety.

### Human testing and release

- Shadow mode: generate alongside existing analyst workflow, no external send.
- Blind reviewers compare drafts to gold-standard briefings; record defects.
- Red team wrong-tenant, malicious email text, stale values, fake news, and
  source unavailability; verify fail-closed or visible abstention.
- Roll out to internal pilot with reviewer sign-off and complete audit trail.
- Require documented security, model-risk and data-privacy approvals before
  ingesting real client records or sharing content externally.

## 7. Why this is a meaningful end-to-end prototype

It shows the entire information path: **ingest → resolve → govern → retrieve →
calculate → detect uncertainty → draft → act with human oversight → evaluate**.
It is intentionally transparent and testable. This gives a credible base for
the next engineering iteration: ingestion from actual APIs, vector search,
enterprise identity, richer action tooling and governed deployment.
