"""Presentation of ordinary search results and the saved graph experiment."""
from html import escape
from hashlib import sha256
from pathlib import Path
import json
import streamlit as st
from core import Library, answer, flat, petition_question
from case_documents import read
from ranker import rank

library = st.cache_resource(Library)


def quote(text):
    st.html('<div class="evidence">'+escape(text)+'</div>')


def answer_line(sentence):
    """Keep the complete returned text available, including long extracts."""
    if len(sentence) <= 260:
        st.text(sentence)
        return
    cutoff = sentence.rfind(" ", 160, 240)
    if cutoff < 0:
        cutoff = 240
    st.html('<details class="extract"><summary>' + escape(sentence[:cutoff])
            + '<span class="more">… Read full extract</span></summary>'
            + escape(sentence[cutoff:]) + '</details>')


def citation(label, key, state, value):
    st.button(label,key=key,type="tertiary",on_click=st.session_state.update,
              args=({state:value},))


def results(hits, ans, context, prefix, docs=None):
    # Selection is local to the displayed result list. Keep the original order.
    state = prefix+"_passage"
    previous = st.session_state.get(state)
    active = previous[1] if previous and previous[0]==context else None
    if active is not None and active >= len(hits):
        active = None
    list_id = sha256(repr(context).encode()).hexdigest()[:16]

    def select_passage(label,key,index):
        nonlocal active
        if st.button(label,key=f"{prefix}_{key}_{list_id}",type="tertiary"):
            active = index
            st.session_state[state] = (context,index)

    left,right = st.columns([1.15,1],gap="large")
    with left:
        st.subheader("Short answer",anchor=False)
        if not ans:
            st.info("The supplied sources are insufficient to answer this.")
        for j,(sentence,i) in enumerate(ans):
            cite,body = st.columns([1,8])
            with cite:
                select_passage(f"[{i+1}]",f"cite_{j}",i)
            with body:
                answer_line(sentence)
        st.subheader("Sources",anchor=False)
        for i,h in enumerate(hits):
            d = h["doc"] if docs is None else docs[h["document_id"]]
            select_passage(f"[{i+1}]  {d['title']}",f"source_{i}",i)
            meta = d.get("decision_date") or "Statutory extract"
            if "score" in h:
                meta += f"  /  Rank {i+1}  /  score {h['score']:.4f}"
            st.caption(f"{meta}  /  Characters {h['start']}–{h['end']}")
    with right, st.container(key=prefix+"_evidence"):
        if active is None:
            st.subheader("Source passage",anchor=False)
            st.caption("Select a citation or a numbered source to open the passage here.")
            return
        h = hits[active]
        d = h["doc"] if docs is None else docs[h["document_id"]]
        st.subheader(f"Passage [{active+1}]",anchor=False)
        st.write(d["title"])
        st.caption(f"{d['document_id']}  /  Characters {h['start']}–{h['end']}")
        quote(h["text"])
        if d.get("page_map"):
            pages = [r["page"] for r in d["page_map"] if r["offset_start"]<h["end"] and r["offset_end"]>h["start"]]
            pdf = Path(d["original_pdf"])
            st.download_button(f"Original PDF, pages {pages}",pdf.read_bytes(),pdf.name,key=prefix+"_pdf")
        else:
            st.download_button("Full source text",d["text"],d["document_id"]+".txt",key=prefix+"_text")


def use_petition(path, key):
    q = petition_question(read(path)[0])
    st.session_state[key] = q
    st.session_state.petition_input = q


def search(lib, matter, files):
    if lib.error:
        st.warning(lib.error + " Showing keyword results only.")
    key = "q_"+matter
    st.header("Research the law",anchor=False)
    if matter=="matter-a":
        query,action = st.columns([3,1],vertical_alignment="bottom")
        if action.button("Use the petition's question",on_click=use_petition,
                         args=(files["petition.pdf"],key),width="stretch"):
            if not st.session_state.petition_input:
                st.warning("No explicit research issue found.")
    else:
        query=st
    q = query.text_input("Question",key=key,placeholder="Enter a question and press Enter",
                         on_change=st.session_state.pop,args=("petition_input",None))
    petition_mode = bool(q and matter=="matter-a" and q==st.session_state.get("petition_input"))
    mode = st.radio("Mode", ["hybrid","sparse","dense","Hybrid + reranker"],
                    format_func=lambda x:x[0].upper()+x[1:],horizontal=True)
    models = json.load(open("models.json"))
    preferred = models["preferred"]
    st.caption(f"Public library  /  {len(lib.docs)} records  /  {sum(int(d['word_count']) for d in lib.docs):,} words"
               + ("  /  Supreme Court of India" if petition_mode else ""))
    if q:
        filters = {"court":"Supreme Court of India"} if petition_mode else {}
        if mode=="Hybrid + reranker":
            pool = lib.search(q, "hybrid", 20, **filters)
            hits = rank(q, pool, models["runs"][preferred]["weights"])
            st.caption("Scores are model logits. The answer uses the top five.")
        else:
            hits = lib.search(q, mode, **filters)
        ans = answer(q,hits[:5])
        results(hits,ans,(matter,q,mode,petition_mode),"research")
    with st.expander("Technical details"):
        st.write("Validation choice C =", preferred)
        st.caption("Short training passages may favour word overlap over legal relevance.")
        st.json(models,expanded=False)
        scores = json.load(open("scores.json"))
        st.table(scores["means"])
        st.caption("Each order lists document, start, end and model score. Baseline scores are blank.")
        st.json(scores["results"],expanded=False)
        st.dataframe([json.loads(x) for x in open("pairs.jsonl",encoding="utf8")])


def graph(lib):
    docs = {d["document_id"]:d for d in lib.docs}
    paths = json.load(open("paths.json"))
    links = json.load(open("links.json"))
    source = paths["Q01"]["path"]["source"]
    target = next(e for e in links if e["node"]==source["node"] and e["relation"]=="defines")
    st.header("Judgment → Section 74 → Act extract",anchor=False)
    st.caption("A link in the public library. The judgment records counsel’s argument. A mention alone does not show the court agreed.")
    a,b = st.columns(2,gap="large")
    for col,e in [(a,source),(b,target)]:
        d = docs[e["id"]]
        t = d["text"]
        pos = e["anchor"]
        if e is source:
            start = t.rfind(". ",0,e["start"])+2
            end = t.index(". ",pos)+1
        else:
            start = pos
            end = t.index("Explanation.",pos)
        with col:
            st.write(d["title"])
            quote(flat(t[start:end]))
            st.caption(f"{e['id']}  /  Characters {start}–{end}")
    st.header("Saved search paths",anchor=False)
    st.caption("These runs used the filters below. The example above shows how the sources connect across the library.")
    c1,c2=st.columns([1,2])
    case=c1.selectbox("Test case",list(paths))
    setting=c2.radio("Graph links",["off","on"],format_func=str.title,horizontal=True,index=1)
    item=paths[case]
    st.write(item["question"])
    st.caption("  /  ".join(f"{k.replace('_',' ').title()} — {v}" for k,v in item["filters"].items() if v))
    path=item["path"]
    if setting=="on":
        if "reason" in path:
            st.write(path["reason"])
        else:
            src,dst=path["source"],path["target"]
            st.write(f"{docs[src['id']]['title']} → {src['node']} → {docs[dst['id']]['title']}")
            with st.expander("Supporting text and retrieved passage"):
                for edge in [src,dst]:
                    st.caption(edge["id"])
                    quote(edge["support"])
                st.caption(f"Retrieved passage  /  Character {path['start']}")
                quote(path["retrieved"])
    results(item[setting]["hits"],item[setting]["answer"],(case,setting),"graph",docs)
    with st.expander("Technical details"):
        st.table(json.load(open("graph_scores.json"))["means"])
        st.json(path,expanded=False)
