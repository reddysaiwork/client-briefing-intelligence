# Client Meeting Briefing Intelligence — AI Engineer Prototype

An end-to-end **synthetic** prototype matching the supplied candidate assignment.
It unifies structured CRM records and unstructured meeting notes, performs identity
resolution and duplicate removal, retrieves approved evidence, constructs a cited
brief, flags conflicts and restricted sources, and can optionally use an LLM to
rewrite the deterministic facts as an executive narrative.

**Repository:** [github.com/reddysaiwork/client-briefing-intelligence](https://github.com/reddysaiwork/client-briefing-intelligence) (private)

**What it does not claim:** This is **not** production ready. The role drop-down is
a permission demonstration, not actual SSO. The news is fictional, the data is
synthetic, and the default FTS5 search is keyword search rather than embedding RAG.

## Clone and set up

```bash
git clone https://github.com/reddysaiwork/client-briefing-intelligence.git
cd client-briefing-intelligence
python3 -m venv .venv
source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Optional LLM wording: copy `.env.example` to `.env`, set `OPENAI_API_KEY` locally
(never commit `.env`). The app loads `.env` on startup via `engine.load_local_env()`.

Run the UI:

```bash
python -m streamlit run app.py
```

## Architecture (as implemented)

```mermaid
flowchart TD
    A["sample_data.json synthetic pack"] --> B["connect(): ingest & identity resolve"]
    B --> C["Dedup / quarantine unknown client_ref"]
    C --> D["SQLite tables: CRM structured fields"]
    C --> E["SQLite FTS5: document keyword index"]
    D --> F["resolve_account() + role allowed_roles"]
    E --> G["search_documents() authorized FTS5"]
    F --> H["build_brief(): deterministic cited sections"]
    G --> H
    H --> I["app.py: Streamlit brief, search, agenda, export"]
    H --> J["generate_llm_narrative() optional wording"]
    J --> I
    H --> K["run_cli.py / as_markdown() export"]
```

**LLM boundary:** `generate_llm_narrative()` receives only pre-built briefing
sections (JSON); it does not query the database, resolve clients, or change records.

## Briefing requirements coverage

| Business question | Briefing section / behavior | Implementation |
| --- | --- | --- |
| Who is the client and what matters in the relationship? | **Client & relationship** | Account master, contacts, products, owner, meeting dates, summary with citation IDs (`engine.build_brief`) |
| What changed since the last interaction? | **What changed since last meeting** | Documents dated after `last_meeting`, access-filtered (`engine.build_brief`) |
| What did the client ask, say or commit; what remains open? | **Commitments & open actions** | Open/overdue actions linked to authorized source documents |
| Which metrics or performance are material? | **Material metrics & performance** | SQL metrics with period-over-period deltas (no LLM) |
| Which opportunities to discuss, and what evidence supports them? | **Evidence-backed opportunities** | Pipeline rows tied to `source_doc_id` and doc visibility |
| Which recent news or events should shape the conversation? | **Approved news & conversation prompts** | `approved=1` news within 45-day window |
| What is uncertain, conflicting or unavailable? | **Uncertainty & exceptions** | Conflicting claims, stale documents (>180 days), explicit sample limits |

## Prerequisites

- Python 3.10 or higher; `python --version`
- A terminal (VS Code terminal, PowerShell, or macOS/Linux Terminal)
- Optional: an OpenAI API key for an LLM-written narrative. The core demo runs
  without any API key, network, or paid service.

## Run on Windows (PowerShell)

Unzip or clone the project, open its folder in VS Code, and open **Terminal → New Terminal**.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the `http://localhost:8501` URL displayed in the terminal. If activation is
blocked by policy, skip activation and use:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Run without Streamlit (CLI)

Core briefing (no third-party packages required):

```bash
python run_cli.py --client AMG --role analyst
```

Access-control failure example:

```bash
python run_cli.py --client AMG --role guest
```

## Optional: LLM draft

Set `OPENAI_API_KEY` in `.env` or your environment (do not put real keys in source
or GitHub). Optionally set `OPENAI_MODEL`. Then click **Generate wording with LLM**, or:

```bash
python run_cli.py --client AMG --role analyst --llm
```

The implementation uses the Responses API with `store=False`. The LLM receives
only deterministic cited bullets, not unrestricted database access, and cannot
update CRM. Simple citation-ID validation rejects a response with unknown IDs.
The draft still requires human review and a much stronger factuality evaluator
before production use.

## Automated tests

```bash
python -m unittest discover -s tests -v
```

**Last verified run** (local, `tests/test_engine.py`):

```text
test_alias_resolution ... ok
test_ambiguous_alias_is_rejected ... ok
test_as_of_date_does_not_use_future_records ... ok
test_client_isolation ... ok
test_conflict_not_hidden ... ok
test_coverage_role_can_read_restricted_record ... ok
test_duplicate_and_unknown_identity_quarantined ... ok
test_full_text_search_returns_authorized_result ... ok
test_guest_cannot_read_client ... ok
test_only_approved_news_is_included ... ok
test_overdue_open_action_flagged ... ok
test_restricted_data_not_in_analyst_brief_or_search ... ok
test_revenue_delta_computed_from_structured_values ... ok
test_stale_document_warned ... ok
test_unknown_client_fails_closed ... ok

----------------------------------------------------------------------
Ran 15 tests in 0.013s

OK
```

Tests cover aliases, ambiguous and missing IDs, duplicate records, role restrictions,
approved news, conflicting dates, stale records, overdue actions, SQL metric deltas,
as-of-date filtering, keyword retrieval, and client separation.

## Demo click-through

1. In the sidebar, select **Asterion Manufacturing Group**, role **analyst**,
   briefing date **2026-12-01**.
2. In **Briefing & actions**, expand **Material metrics**. Show relationship
   revenue increased from USD 5.8m to 6.2m and payment volume from 105m to 120m.
   Every numerical statement includes its source ID.
3. Expand **Commitments & open actions**: reconciliation issue `SR-448` is overdue;
   the pilot proposal is due 2026-12-02.
4. Expand **Uncertainty & exceptions**: the ERP timing moved from December
   (D1) to January (D2), but remains unconfirmed. The old briefing D3 is stale.
5. Open **Evidence search** and search `ERP reconciliation`. Show real indexed
   email/meeting text, its date, access label, and citation ID.
6. Open **Data quality & controls**: one duplicate removed; one record with an
   unknown client is quarantined. Explain why no guessing is safer.
7. Return to the sidebar and switch **analyst → coverage**. The restricted D4
   now becomes visible. Switch back; D4 disappears from search and evidence.
8. Switch to **guest**: the entire client is blocked.
9. Switch back to **analyst**. Select open actions and download a meeting agenda.
   Download the full cited briefing.
10. If an API key is available, click **Generate wording with LLM**. Show how
    the output is separated from source facts and labeled review-required.

## Submission package (this repository)

All paths below are present in the Git repository on `main`:

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit UI: briefing, evidence search, agenda, exports, optional LLM button |
| `engine.py` | Ingestion, SQLite + FTS5, identity resolution, access rules, briefing assembly, optional LLM wrapper |
| `run_cli.py` | CLI briefing without Streamlit |
| `sample_data.json` | Synthetic structured and unstructured evaluation data pack |
| `tests/test_engine.py` | Fifteen automated safety and behavior tests |
| `requirements.txt` | `streamlit`, `openai` (LLM optional) |
| `README.md` | Setup, architecture, requirements mapping, demo steps (this file) |
| `ARCHITECTURE.md` | Design walkthrough, LLM boundaries, evaluation plan |
| `DEMO_SCRIPT.md` | Five-minute interview narrative |
| `.env.example` | Placeholder environment variables (no secrets) |
| `.gitignore` | Excludes `.env`, `.venv`, caches |

**Not in Git:** `.env` (local API keys), `.venv/`, `__pycache__/`, `.streamlit/secrets.toml`.

For submission artifacts outside the repo, reviewers may also want a short screen
recording, a screenshot of the test run above, and `ARCHITECTURE.md` as the
architecture write-up. Do not claim real CRM access or include credentials.

## Security note for reviewers

Before push, tracked files were checked for API key patterns; `.env` is listed in
`.gitignore` and was not committed. Clone instructions use `.env.example` only.
Rotating any key that was ever stored only on a developer machine is still
recommended if it may have been exposed outside `.gitignore`.