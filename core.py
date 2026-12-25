import json, re, hashlib, pathlib
import numpy as np, pymupdf as fitz
from rank_bm25 import BM25Okapi

DATA = pathlib.Path("data")
AMOUNT = r"INR\s?[\d,]*\d"
DATE = r"\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}"
LAW = r"[Ss]ection\s+\d+[A-Z]?"
tok = lambda s: re.findall(r"\w+", s.lower())
flat = lambda s: re.sub(r"\s+", " ", s).strip()

def read_pdf(path, page=1, lang="eng", force=False):
    p = open_pdf(path)[page - 1]
    text = p.get_text()
    # empty or garbled native text -> OCR
    if not force and len(text.strip()) > 40 and "\ufffd" not in text:
        return text, "native"
    tp = p.get_textpage_ocr(language=lang, dpi=300, full=True,
                            tessdata=str(pathlib.Path("tessdata").resolve()))
    return p.get_text(textpage=tp), "ocr"

def samples():
    return {pathlib.Path(r["path"]).name: (pathlib.Path(r["path"]),r["pages"][0],
            "hin+eng" if r["language"]=="hi" else "eng")
            for r in json.load(open(DATA/"required_inputs.json"))["pdf_processing_samples"]}

def entities(text):
    return [(k, m.group(), m.start()) for k, r in [("amount", AMOUNT), ("date", DATE), ("law", LAW)]
            for m in re.finditer(r, text)]

def sentences(text):
    return [flat(s) for s in re.split(r"(?<=[.?!])\s+(?=[A-Z])", text) if s.strip()]

def passages(doc, size=1200, step=900):
    t = doc["text"]
    for a in range(0, max(len(t) - (size - step), 1), step):
        yield {"doc": doc, "start": a, "end": min(a + size, len(t)), "text": t[a:a + size]}

class Library:
    def __init__(self, dense=True):
        self.docs = [json.loads(l) for l in open(DATA / "clean_corpus/documents.jsonl", encoding="utf-8")]
        self.filters = {}
        self.ps = [p for d in self.docs for p in passages(d)]
        self.bm25 = BM25Okapi([tok(p["text"]) for p in self.ps])
        self.vec, self.error = None, None
        if dense:
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
                key = hashlib.sha256("".join(p["text"] for p in self.ps).encode()).hexdigest()[:12]
                f = pathlib.Path(f"dense_{key}.npy")
                if f.exists():
                    self.vec = np.load(f)
                else:
                    self.vec = self.model.encode([p["text"] for p in self.ps], batch_size=64,
                                                 normalize_embeddings=True, show_progress_bar=True)
                    np.save(f, self.vec)
            except Exception as e:
                self.error = f"Dense index step failed: {type(e).__name__}: {e}"

    def allowed(self, d, court=None, date_to=None, kind=None):
        return ((not court or d.get("court") == court)
                and (not date_to or (d.get("decision_date") or "9999") <= date_to)
                and (not kind or d.get("document_type") == kind))

    def search(self, q, mode="hybrid", k=5, **flt):
        cache = flt.pop("cache", True)
        key = tuple(sorted(flt.items()))
        ok = self.filters.get(key) if cache else None
        if ok is None:
            ok = [i for i, p in enumerate(self.ps) if self.allowed(p["doc"], **flt)]
            if cache and len(self.filters)<32:
                self.filters[key] = ok
        runs = []
        if mode in ("sparse", "hybrid") or self.vec is None:
            s = self.bm25.get_scores(tok(q))
            runs.append(sorted(ok, key=lambda i: -s[i])[:100])
        if mode in ("dense", "hybrid") and self.vec is not None:
            s = self.vec @ self.model.encode(q, normalize_embeddings=True)
            runs.append(sorted(ok, key=lambda i: -s[i])[:100])
        fused = {}  # reciprocal rank fusion
        for run in runs:
            for r, i in enumerate(run):
                fused[i] = fused.get(i, 0) + 1 / (60 + r + 1)
        return [self.ps[i] for i in sorted(fused, key=lambda i: -fused[i])[:k]]

def answer(q, hits, n=4):
    words = {w for w in tok(q) if len(w) > 3}
    best = [max(((len(words & set(tok(s))), s) for s in sentences(h["text"])), default=(0, "")) for h in hits]
    return [(s, i) for i, (score, s) in enumerate(best) if score >= 2][:n]

def payment(text):
    out = {"status": ("missing", ""), "amount": ("missing", ""), "date": ("missing", "")}
    for s in sentences(text):
        amt = re.search(rf"(?:received(?: only)?|paid|payment of)\s+({AMOUNT})|({AMOUNT})\s+was\s+(?:paid|received)", s)
        if amt and out["amount"][0] == "missing":
            out["amount"] = (amt.group(1) or amt.group(2), s)
            d = re.search(DATE, s)
            if d: out["date"] = (d.group(), s)
        if re.search(r"completed in full|paid in full", s): out["status"] = ("fully paid", s)
        elif re.search(r"received only|remains unpaid|partially paid", s) and out["status"][0] == "missing":
            out["status"] = ("partially paid", s)
    return out

def check(claim, passage):
    c, p = flat(claim), flat(passage)
    for name, rx in [("amount", AMOUNT), ("date", DATE)]:
        miss = set(re.findall(rx, c)) - set(re.findall(rx, p))
        if miss: return "unsupported", f"{name} not in cited passage: {', '.join(miss)}"
    neg = lambda s: bool(re.search(r"\b(not|no|never|denies)\b", s.lower().replace("no-dues", "")))
    words = {w for w in tok(c) if len(w) > 3}
    share = len(words & set(tok(p))) / max(len(words), 1)
    if neg(c) != neg(p): return "needs review", "negation differs between claim and passage"
    if share >= 0.5 or re.findall(AMOUNT, c):
        return "supported", f"amounts/dates match; word overlap {share:.0%}"
    return "needs review", f"low word overlap ({share:.0%})"

def petition_question(text):
    import unicodedata
    body = flat(unicodedata.normalize("NFKC", text))
    issue = re.search(r"\bwhether ([^.?!]+)", body, re.I)
    return "Is it true that " + issue[1] + "?" if issue else ""

def open_pdf(source):
    return fitz.open(stream=source,filetype="pdf") if isinstance(source,bytes) else fitz.open(source)

def digest(source):
    return hashlib.sha256(source if isinstance(source,bytes) else source.read_bytes()).hexdigest()

def duplicate(raw, files):
    key=digest(raw)
    return next((name for name,src in files.items() if digest(src)==key),None)

def failure_demo():
    try:
        read_pdf(b"invalid file")
    except Exception as exc:
        return f"Cannot read this PDF. Try another copy. Diagnostic: PDF open / {type(exc).__name__}"
    raise AssertionError("invalid input opened")
