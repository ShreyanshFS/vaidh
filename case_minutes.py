"""The existing minutes view, shared by the document pane and the old Minutes URL."""
import json
import re
import streamlit as st
from meeting import OUT, LABELS, load, examples, predict
from core import DATE


def minutes():
    if not (OUT / "log.json").exists():
        st.error("Model load failed. Run python meeting.py first.")
        return
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    row = next(r for r in load("public_eval") if r["source_file"].endswith("client_a_meeting.txt"))
    ex = examples([row])
    pred = predict(AutoModelForSequenceClassification.from_pretrained(OUT), AutoTokenizer.from_pretrained(OUT), ex)
    text = open(row["source_file"], encoding="utf-8").read()
    st.subheader("Meeting minutes", anchor=False)
    st.caption("Client A  /  Predicted roles. Open a statement to read the transcript.")
    for i, role in enumerate(LABELS):
        items = [e["span"] for e, p in zip(ex, pred) if p == i and role != "OTHER"]
        if items:
            st.markdown("**" + role.replace("_", " ").title() + "**")
        for s in items:
            with st.expander(s["text"]):
                a = s["offset_start"]
                st.caption(f"{s['turn_id']}  /  {s['speaker']}  /  characters {a}-{s['offset_end']}")
                st.text(text[max(a - 200, 0):s["offset_end"] + 200])
                if role == "ACTION_ITEM":
                    who = re.match(r"(Nisha|Arjun|Meera)\b|(I) will", s["text"])
                    when = re.search(DATE, s["text"])
                    st.write("Responsible:", (s["speaker"] if who.group(2) else who.group(1)) if who else "not stated")
                    st.write("Deadline:", when.group() if when else "not stated")
            if re.search(r"cancel|no longer|instead|revis|withdraw", s["text"], re.I):
                st.caption("Changes or cancels earlier work. Check before acting.")
    with st.expander("Technical details"):
        st.write("Model comparison across ten public evaluation meetings")
        log = json.load(open(OUT / "log.json"))
        for name in ["initial", "fine_tuned"]:
            st.write(f"{name}: macro-F1 {log[name]['macro_f1']:.3f}")
            st.dataframe(log[name]["per_class"])
