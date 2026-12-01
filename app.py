"""Streamlit UI: streamlit run app.py"""
from datetime import date

import streamlit as st

from engine import (as_markdown, build_brief, connect,
                    generate_llm_narrative, search_documents)


st.set_page_config(page_title="Client Meeting Intelligence", page_icon="📋", layout="wide")
st.title("Client Meeting Intelligence")
st.caption("Evidence-backed meeting preparation | SYNTHETIC DATA | Human review required")

db, ingestion = connect()
account_options = [row["name"] for row in db.execute("SELECT name FROM accounts ORDER BY id")]
with st.sidebar:
    st.header("Meeting context")
    client = st.selectbox("Client", account_options)
    role = st.selectbox("Demo role (not real authentication)", ["analyst", "coverage", "guest"])
    as_of = st.date_input("Briefing date", date(2026, 12, 1))
    st.info("This prototype uses role simulation, not identity-provider login or enterprise authorization.")

try:
    brief = build_brief(db, client, role, as_of)
except (ValueError, PermissionError) as exc:
    st.error(str(exc))
    st.stop()

account = brief["account"]
st.subheader(account["name"])
col1, col2, col3, col4 = st.columns(4)
col1.metric("Relationship owner", account["owner"])
col2.metric("Last meeting", account["last_meeting"])
col3.metric("Next meeting", account["next_meeting"])
col4.metric("Source records", len(brief["evidence"]))

tab_brief, tab_search, tab_controls, tab_design = st.tabs(
    ["Briefing & actions", "Evidence search", "Data quality & controls", "How it works"])

with tab_brief:
    st.warning("Draft briefing. Verify dated figures, unresolved issues, and conflicting sources before any client use.")
    for title, items in brief["sections"].items():
        with st.expander(title, expanded=title in ("Client & relationship", "Uncertainty & exceptions")):
            for line in items:
                st.markdown("- " + line)

    st.divider()
    st.subheader("Meeting agenda builder")
    st.write("Select open tasks to discuss. This changes a local agenda only; it does not update CRM.")
    selected = []
    for action in db.execute("SELECT id, action, owner, due FROM actions WHERE account_id=? AND status='Open' ORDER BY due",
                             (account["id"],)):
        if action["id"] not in brief["evidence"]:
            continue
        if st.checkbox(f"{action['action']} · {action['owner']} · due {action['due']}",
                       key=f"agenda-{account['id']}-{action['id']}"):
            selected.append(f"- {action['action']} ({action['owner']}, due {action['due']}) [{action['id']}]")
    if selected:
        st.download_button("Download selected meeting agenda", "# Meeting agenda\n\n" + "\n".join(selected),
                           file_name="meeting_agenda.md", mime="text/markdown")
    st.download_button("Download cited briefing (.md)", as_markdown(brief),
                       file_name=f"briefing_{account['id']}.md", mime="text/markdown")

    st.divider()
    st.subheader("Optional LLM-written executive narrative")
    st.caption("Requires OPENAI_API_KEY. The LLM rewrites preassembled factual bullets; the data retrieval, calculations, access checks, and citations are deterministic.")
    if st.button("Generate wording with LLM"):
        try:
            st.session_state["llm_draft"] = generate_llm_narrative(brief)
            st.session_state["llm_context"] = (account["id"], role, str(as_of))
        except Exception as exc:
            st.error(f"LLM wording unavailable or validation failed: {exc}")
    if st.session_state.get("llm_context") == (account["id"], role, str(as_of)):
        st.info("AI draft: not independently fact-checked; review against the cited briefing.")
        st.write(st.session_state.get("llm_draft", ""))

with tab_search:
    search = st.text_input("Search indexed notes, emails, and prior briefs", "ERP reconciliation")
    hits = search_documents(db, account["id"], role, search, as_of)
    st.caption(f"{len(hits)} matching authorized documents (FTS5 retrieval)")
    for item in hits:
        with st.expander(f"[{item['id']}] {item['title']} — {item['date']}"):
            st.write(item["text"])
            st.caption(f"Type: {item['type']} | Access: {item['access']}")
    st.subheader("Full evidence index")
    for evidence in brief["evidence"].values():
        with st.expander(f"[{evidence['id']}] {evidence['kind']}: {evidence['title']}"):
            st.caption(f"Date: {evidence['date']} | Visibility: {evidence['access']}")
            st.write(evidence["text"] or "Structured source record")

with tab_controls:
    st.subheader("Ingestion quality report")
    c1, c2, c3 = st.columns(3)
    c1.metric("Raw documents", ingestion["raw_documents"])
    c2.metric("Exact duplicates removed", ingestion["duplicates_removed"])
    c3.metric("Quarantined: unresolved identity", len(ingestion["unresolved_documents"]))
    st.write("Quarantined document IDs:", ", ".join(ingestion["unresolved_documents"]) or "None")
    st.write("Document IDs visible to this role:", ", ".join(brief["authorized_document_ids"]))
    st.success("Unapproved news is excluded. Restricted notes are filtered before retrieval and LLM context assembly.")
    st.error("Production requirements not implemented: real SSO/RBAC, row-level entitlements, audit logs, deletion and retention, encryption, reviewer approvals, continuous testing.")
    st.write("Safety cases: alias mapping, duplicate removal, missing identifiers, restricted records, stale briefings, conflicting go-live dates, approved-news filtering.")

with tab_design:
    st.markdown("""
    **Pipeline:** Synthetic CRM + documents + approved research → normalize / resolve identity →
    SQLite structured tables + FTS5 document index → authorized SQL and keyword retrieval →
    deterministic evidence-backed briefing → optional LLM wording → human approval / export.

    **LLM responsibility:** Rewrite a curated, cited fact set. It does **not** resolve client IDs,
    calculate metrics, grant access, invent news, or execute CRM updates.

    **Prototype limitations:** The FTS5 retriever is keyword-based, not semantic embeddings;
    permissions are demo role settings, not verified enterprise identities; input data is synthetic.
    """)
