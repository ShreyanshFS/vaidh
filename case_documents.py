"""Document presentation. Only the in-memory page used for the preview is marked."""
import streamlit as st
from core import DATA, digest, duplicate, entities, fitz, flat, open_pdf, read_pdf, samples
from case_minutes import minutes

TITLES = {
    "petition.pdf": "Petition",
    "response_v1.pdf": "Original reply (v1)",
    "response_v2.pdf": "Corrected reply (v2)",
    "private_note.pdf": "Private matter note",
    "response.pdf": "Reply",
    "statute-contract_source_en.pdf": "Contract Act, English",
    "statute_contract_source_hi.pdf": "Contract Act, Hindi",
    "controlled_ocr_en_scan.pdf": "Sample scan, English",
    "controlled_ocr_hi_scan.pdf": "Sample scan, Hindi",
}


def read(path, *args):
    try:
        return read_pdf(path, *args)
    except Exception as e:
        st.error(f"Text extraction failed for {getattr(path, 'name', 'upload')}: {type(e).__name__}: {e}")
        return "", "failed"


def boxes(page, text, how, lang, start, value):
    # Follow the same reading order as the extracted text, including repeated values.
    tp = None
    if how == "ocr":
        tp = page.get_textpage_ocr(language=lang, dpi=300, full=True,
                                   tessdata=str((DATA.parent / "tessdata").resolve()))
    cursor = 0
    end = start + len(value)
    found = []
    for word in page.get_text("words", textpage=tp):
        left = text.find(word[4], cursor)
        if left == -1:
            continue
        cursor = left + len(word[4])
        if left >= end:
            break
        if cursor > start:
            found.append(fitz.Rect(word[:4]))
    return found


def render_page(source, number, text, how, lang, selected):
    with open_pdf(source) as pdf:
        page = pdf[number - 1]
        if selected:
            _, value, start = selected
            marks = boxes(page, text, how, lang, start, value)
            if not marks:
                st.warning("The text has no matching page coordinates. Check the extract.")
            for rect in marks:
                page.draw_rect(rect, color=(.09,.31,.28), width=.6,
                               fill=(.09,.31,.28), fill_opacity=.23)
        return page.get_pixmap(dpi=140).tobytes("png")


def add_file(files, matter, client, uploads):
    with st.expander("Add a PDF"):
        uploaded = st.file_uploader("Add PDF to "+client, type="pdf", key="upload_"+matter)
        if uploaded:
            raw = uploaded.getvalue()
            known = duplicate(raw, {**files, **{p.name:p for p in (DATA/"raw_pdfs").glob("*.pdf")
                                                  if "duplicate" not in p.name}})
            if known:
                st.info(f"Identical content already available as {known} | SHA-256 {digest(raw)}")
            else:
                try:
                    with open_pdf(raw) as doc:
                        doc[0].get_text()
                    key = f"{uploaded.name} | {digest(raw)[:12]}"
                    files[key] = uploads[key] = raw
                    st.success("Saved for this client session. Select the file under Document.")
                except Exception as exc:
                    st.error(f"PDF open failed. Check the file and retry. {type(exc).__name__}")


def documents(matter, client, private, reply, legacy=False):
    uploads = st.session_state.setdefault("uploads_"+matter, {})
    files = {**private, **uploads}
    public = samples()
    choose, add = st.columns([3, 1], vertical_alignment="bottom")
    with add:
        add_file(files, matter, client, uploads)
    files.update({key:v[0] for key,v in public.items()})
    name = choose.selectbox("Document", list(files), key="file_"+matter,
                            format_func=lambda n:TITLES.get(n,n))
    _, page, lang = public.get(name, (None,1,"eng"))
    if name in uploads:
        with open_pdf(files[name]) as doc:
            page = st.number_input("Page",1,len(doc),key="page_"+matter+name)
        lang = st.selectbox("OCR language", ["eng","hin+eng"])
    left, right = st.columns([1.48,1],gap="large")
    with right, st.container(key="notes"):
        view = "Details"
        if matter == "matter-a":
            view = st.radio("Document notes",["Details","Meeting minutes"],horizontal=True,
                            index=int(legacy),label_visibility="collapsed",key="pane_"+str(legacy))
        with st.expander("Reading options"):
            force = st.checkbox("Use OCR even with selectable text",value=lang=="hin+eng",
                                key="ocr_"+matter+name)
            st.caption("SHA-256  " + digest(files[name]))
        text,how = read(files[name],page,lang,force)
        selected = None
        if view == "Meeting minutes":
            minutes()
        else:
            if matter=="matter-b":
                note = read(private["private_note.pdf"])[0]
                with st.expander("Invoice account"):
                    st.caption("Private matter note  /  Page 1")
                    st.text(flat(note.partition("B1.")[2].partition("B3.")[0]))
            details = entities(text)
            context = (matter,name,page,lang,how)
            previous = st.session_state.get("mark")
            if previous and previous[0]==context and previous[1] in details:
                selected = previous[1]
            st.caption("Select a detail to highlight it on the page." if details else
                       "No amounts, dates or legal references detected.")
            for kind,title in [("amount","Amounts"),("date","Dates"),("law","Legal references")]:
                group = [item for item in details if item[0]==kind]
                if not group:
                    continue
                st.subheader(title,anchor=False)
                for item in group:
                    _,val,pos = item
                    duplicate_value = sum(flat(v)==flat(val) for _,v,_ in group)>1
                    label = flat(val)
                    if duplicate_value:
                        label += "  /  occurrence " + str(sum(flat(v)==flat(val) and a<=pos for _,v,a in group))
                    if st.button(label,key=f"detail_{matter}_{name}_{page}_{pos}",type="tertiary"):
                        selected = item
                        st.session_state.mark = (context,item)
            if selected:
                _,value,pos = selected
                st.caption(f"Page {page}  /  Character {pos}")
                st.text(text[max(pos-90,0):pos+130])
                if st.button("Clear highlight"):
                    selected = None
                    st.session_state.pop("mark",None)
                    st.rerun()
            with st.expander("Extracted text"):
                st.text(text)
    with left, st.container(key="page_preview"):
        scope = "Shared" if name in public else client
        st.caption(f"{scope}  /  {name}  /  Page {page}  /  {how} extraction")
        if name=="response_v1.pdf":
            st.caption("Original copy. A corrected reply is available." if reply==name else
                       "Original copy. The corrected reply is in use.")
        st.image(render_page(files[name],page,text,how,lang,selected),width="stretch")
