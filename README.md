# Client Meeting Briefing Intelligence — AI Engineer Prototype

An end-to-end **synthetic** prototype matching the supplied candidate assignment.
It unifies structured CRM records and unstructured meeting notes, performs identity
resolution and duplicate removal, retrieves approved evidence, constructs a cited
brief, flags conflicts and restricted sources, and can optionally use an LLM to
rewrite the deterministic facts as an executive narrative.

**What it does not claim:** This is **not** production ready. The role drop-down is
a permission demonstration, not actual SSO. The news is fictional, the data is
synthetic, and the default FTS5 search is keyword search rather than embedding RAG.

## 1. Prerequisites

- Python 3.10 or higher; `python --version`
- A terminal (VS Code terminal, PowerShell, or macOS/Linux Terminal)
- Optional: an OpenAI API key for an LLM-written narrative. The core demo runs
  without any API key, network, or paid service.

## 2. Run on Windows (PowerShell)

Unzip the project, open its folder in VS Code, and open **Terminal → New Terminal**.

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

## 3. Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 4. Run without Streamlit (standard-library CLI)

This command needs **no third-party packages**:

```bash
python run_cli.py --client AMG --role analyst
```

To show an access-control failure:

```bash
python run_cli.py --client AMG --role guest
```

## 5. Optional: enable the LLM draft

Set `OPENAI_API_KEY` in your terminal/session (do not put a real key into source
code or upload it to GitHub). You can optionally set `OPENAI_MODEL` to a model
enabled for your API account. Then click **Generate wording with LLM**, or:

```bash
python run_cli.py --client AMG --role analyst --llm
```

The implementation uses the Responses API with `store=False`. The LLM receives
only deterministic cited bullets, not unrestricted database access, and cannot
update CRM. Simple citation-ID validation rejects a response with unknown IDs.
The draft still requires human review and a much stronger factuality evaluator
before production use.

## 6. Run tests

```bash
python -m unittest discover -s tests -v
```

Tests cover aliases, ambiguous and missing IDs, duplicate records, role restrictions,
approved news, conflicting dates, stale records, overdue actions, SQL metric deltas,
as-of-date filtering, keyword retrieval, and client separation.

## 7. Demo click-through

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

## 8. Submission package

- `app.py` — interactive prototype and agenda workflow
- `engine.py` — ingestion, SQL retrieval, identity resolution, guardrails,
  briefing assembly, optional LLM wrapper
- `sample_data.json` — synthetic structured and unstructured test pack
- `tests/test_engine.py` — automatic evaluation / negative testing
- `run_cli.py` — offline run option
- `ARCHITECTURE.md` — engineering walkthrough and evaluation plan
- `DEMO_SCRIPT.md` — five-minute interview narrative and questions

For a take-home submission, include the source folder/ZIP, a screenshot or
3–5-minute screen recording, test-output screenshot, and a one-page architecture
explanation. Never include secrets or claim it has real CRM access.
