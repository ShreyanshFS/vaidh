import streamlit as st
from pathlib import Path
from case_file import case_file

st.set_page_config(page_title="Vaidh | Case file", layout="wide")
st.html(Path("case.css").read_text(encoding="utf8"))
st.navigation([
    st.Page(case_file, title="Case file", default=True),
    st.Page("pages/Minutes.py", title="Meeting minutes", url_path="Minutes"),
], position="hidden").run()
