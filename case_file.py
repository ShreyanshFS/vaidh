"""Streamlit case file. Private document choices use the current client's folder."""
import json
from contextlib import contextmanager
import streamlit as st
from core import DATA, check, failure_demo, payment
from case_documents import documents, read, TITLES
from case_research import citation, graph, library, quote, search

CLIENTS = {"matter-a":"Client A", "matter-b":"Client B"}
PARTIES = {"matter-a":"Aster Components", "matter-b":"Malabar Trading"}
ORIGINAL, CORRECTED = "response_v1.pdf", "response_v2.pdf"


@contextmanager
def client_section(parent, matter, section):
    # Use different Streamlit positions so a new wrapper can never inherit
    # the previous client's children while the rerun streams in.
    with parent:
        if matter == "matter-b":
            st.empty()
        with st.container(key=f"private-{matter}-{section}"):
            yield


def header():
    title,party,version = st.columns([2.2,1,1.3],vertical_alignment="center")
    matter = party.selectbox("Client",list(CLIENTS),format_func=CLIENTS.get,key="client")
    with client_section(version,matter,"version"):
        if matter=="matter-a":
            reply = st.selectbox("Reply in use",[ORIGINAL,CORRECTED],
                                 index=int(st.session_state.get("last_reply")==CORRECTED),
                                 format_func=TITLES.get,key="reply")
            st.session_state.last_reply = reply
        else:
            reply = "response.pdf"
            st.selectbox("Reply in use",["Reply on file"],disabled=True)
    with client_section(title,matter,"title"):
        st.html(f'<div class="eyebrow">Vaidh &nbsp; / &nbsp; Case file &nbsp; / &nbsp; {CLIENTS[matter]}</div>')
        st.title(PARTIES[matter],anchor=False)
    return matter,reply


def payments(matter, files, reply):
    st.header("Payment comparison",anchor=False)
    if matter!="matter-a":
        st.write("No petition is filed for this client. See the private note and reply in Documents.")
        return
    st.caption("These are the parties’ statements. Select a value to read its source.")
    rows = {n:payment(read(files[n])[0]) for n in ("petition.pdf",ORIGINAL,CORRECTED)}
    ledger,side = st.columns([1.65,1],gap="large")
    with ledger, st.container(key="ledger"):
        widths=[1,1.2,1.3]
        for col,label in zip(st.columns(widths),["Field","Petition",TITLES[reply]]):
            col.markdown("**"+label+"**")
        for field in ["status","amount","date"]:
            label,one,two = st.columns(widths,vertical_alignment="center")
            label.write(field.title())
            x,y = (rows[n][field][0] for n in ("petition.pdf",reply))
            if "missing" not in (x,y) and x!=y:
                label.html('<div class="issue">Disputed</div>')
            for col,n in [(one,"petition.pdf"),(two,reply)]:
                value,src=rows[n][field]
                with col:
                    if not src:
                        st.markdown("**missing**")
                    else:
                        citation(value,f"pay_{n}_{field}","payment_source",(n,field))
        if rows["petition.pdf"]["date"][0]=="missing":
            st.caption("The petition gives no payment date.")
        citation("Original citation (v1)","old_reply","payment_source",(ORIGINAL,"amount"))
        st.caption("A newer reply is available." if reply==ORIGINAL else "The corrected reply is in use. Earlier citations still open v1.")
    with side:
        n,field = st.session_state.get("payment_source",(reply,"amount"))
        st.subheader("Source passage",anchor=False)
        st.write(TITLES[n])
        st.caption(f"{n}  /  Page 1  /  {field.title()}")
        if n==ORIGINAL:
            st.markdown("**Newer reply available.** This citation refers to the original copy.")
        elif n==CORRECTED and reply==ORIGINAL:
            st.caption("This citation refers to the corrected copy. The table uses v1.")
        quote(rows[n][field][1])
        if n!=reply:
            citation("Open current reply","current_reply","payment_source",(reply,"amount"))


def claims(matter):
    st.header("Claim checks",anchor=False)
    rows = [json.loads(l) for l in open(DATA / "references/claim_checks.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r.get("matter_id") == matter]
    good = 0
    out = []
    for r in rows:
        ev = r["cited_evidence"]
        src = ev.get("source_file", "")
        if "data/matters/" in src and f"/{matter}/" not in src:
            status, why = "unsupported", "cited file belongs to another client"
            ev = {"exact_text": "(hidden)"}
        else:
            status, why = check(r["claim"], ev["exact_text"])
        ref = "supported" if r["reference_status"].startswith("supported") else "unsupported"
        good += status == ref
        out.append({"id": r["claim_id"], "claim": r["claim"], "evidence": ev["exact_text"],
                    "decision": status, "reason": why, "expected": ref})
    if not rows:
        st.write("No claim checks are filed for this client.")
        return
    st.caption(f"Accuracy {good}/{len(rows)}  /  Each check uses its own cited copy, independent of the reply selector.")
    for row in out:
        with st.expander(f"{row['id']}  /  {row['decision'].title()}  /  {row['claim']}"):
            quote(row["evidence"])
            st.write(row["reason"])
            st.caption("Expected decision  /  "+row["expected"])


def case_file(legacy=False):
    matter,reply=header()
    files = {f.name:f for f in sorted((DATA/"matters"/matter).glob("*.pdf"))}
    doc_tab,search_tab,graph_tab,pay_tab,claim_tab = st.tabs(
        ["Documents","Search","Graph","Compare payments","Claim checks"])
    with client_section(doc_tab,matter,"documents"):
        documents(matter,CLIENTS[matter],files,reply,legacy)
    with client_section(search_tab,matter,"search"):
        lib=library()
        search(lib,matter,files)
    with client_section(graph_tab,matter,"graph"):
        graph(lib)
    with client_section(pay_tab,matter,"payments"):
        payments(matter,files,reply)
    with client_section(claim_tab,matter,"claims"):
        claims(matter)
    with st.expander("Diagnostics"):
        if st.button("Simulate unreadable PDF"):
            st.error(failure_demo())
        st.caption("Sparse search | 10 cases | 4 repeats. Filter cache only. Maximum sampled process RSS.")
        st.table(json.load(open("timing.json"))["table"])
