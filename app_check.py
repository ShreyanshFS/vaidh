"""Streamlit interaction checks against the local application and cached models."""
from streamlit.testing.v1 import AppTest

at=AppTest.from_file("app.py",default_timeout=120).run()

def widget(items,label):
    return next(w for w in items if w.label==label)

def check():
    assert not at.exception,[e.message for e in at.exception]

def press(label):
    widget(at.button,label).click().run()
    check()

def choose(label,value):
    widget(at.selectbox,label).select(value).run()
    check()

def has(items,value):
    return any(value in str(t.value) for t in items)

check()
assert has(at.caption,"Accuracy 7/9")
assert len([e for e in at.expander if e.label.startswith("C0")])==9
press("INR 80,000  /  occurrence 2")
assert has(at.caption,"Character 468")
press("Clear highlight")
widget(at.radio,"Mode").set_value("Hybrid + reranker").run()
press("Use the petition's question")
assert has(at.caption,"Rank 1 ")
next(b for b in at.button if b.key and b.key.startswith("research_cite_0_")).click().run()
check()
assert any("Passage [" in e.value for e in at.subheader)
press("Simulate unreadable PDF")
assert any("FileDataError" in e.value for e in at.error)
press("28 March 2026")
choose("Reply in use","response_v2.pdf")
assert widget(at.button,"30 March 2026")
assert has(at.caption,"response_v1.pdf")
press("30 March 2026")
assert has(at.caption,"response_v2.pdf")
press("Original citation (v1)")
assert has(at.caption,"response_v1.pdf")
choose("Client","matter-b")
assert not any(w.label=="Document notes" for w in at.radio)
assert has(at.text,"160,000") and not has(at.text,"A-CEDAR") and not has(at.text,"28 March")
assert not widget(at.text_input,"Question").value
choose("Client","matter-a")
assert widget(at.selectbox,"Reply in use").value=="response_v2.pdf"
print("Highlight, reranked answer, failure, corrected reply, original source and client switch passed")
