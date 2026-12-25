import json, pathlib
M = pathlib.Path("data/meetings")
OUT = pathlib.Path("meeting_model")
BASE = "sentence-transformers/all-MiniLM-L6-v2"
LABELS = "FACT LEGAL_REFERENCE LEGAL_INTERPRETATION DOCUMENT_STATUS ACTION_ITEM DECISION RECOMMENDATION OPEN_QUESTION RISK SCHEDULED_EVENT DEADLINE OTHER".split()

def load(split):
    return [json.loads(l) for l in open(M / f"{split}.jsonl", encoding="utf-8")]

def examples(rows):
    out = []
    for r in rows:
        prev = ""
        for s in r["spans"]:
            # context = previous span; same rule for every model
            out.append({"meeting": r["meeting_id"], "text": f"{s['speaker']}: {s['text']}",
                        "context": prev, "label": LABELS.index(s["label"]), "span": s})
            prev = s["text"]
    return out

def predict(model, tok, ex):
    import torch
    model.eval()
    preds = []
    with torch.no_grad():
        for i in range(0, len(ex), 32):
            b = ex[i:i + 32]
            x = tok([e["text"] for e in b], [e["context"] for e in b], truncation=True,
                    max_length=128, padding=True, return_tensors="pt")
            preds += model(**x).logits.argmax(-1).tolist()
    return preds

def scores(gold, pred):
    table = []
    for i, name in enumerate(LABELS):
        tp = sum(g == i and p == i for g, p in zip(gold, pred))
        n, m = gold.count(i), pred.count(i)
        pr, rc = (tp / m if m else 0), (tp / n if n else 0)
        table.append({"role": name, "precision": round(pr, 3), "recall": round(rc, 3),
                      "f1": round(2 * pr * rc / (pr + rc), 3) if tp else 0, "count": n})
    return sum(t["f1"] for t in table) / len(LABELS), table

if __name__ == "__main__":
    import torch, random
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    torch.manual_seed(0); random.seed(0)
    tok = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForSequenceClassification.from_pretrained(BASE, num_labels=12)
    train, dev, test = (examples(load(s)) for s in ["train", "dev", "public_eval"])
    gold = [e["label"] for e in test]
    OUT.mkdir(exist_ok=True)
    log = {}
    def report(name):
        pred = predict(model, tok, test)
        f1, table = scores(gold, pred)
        log[name] = {"macro_f1": f1, "per_class": table,
                     "predictions": [[e["meeting"], e["span"]["span_id"], LABELS[g], LABELS[p]]
                                     for e, g, p in zip(test, gold, pred)]}
        print(name, "public_eval macro-F1:", round(f1, 3))
    report("initial")
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    best = -1
    for epoch in range(8):
        model.train(); random.shuffle(train)
        for i in range(0, len(train), 16):
            b = train[i:i + 16]
            x = tok([e["text"] for e in b], [e["context"] for e in b], truncation=True,
                    max_length=128, padding=True, return_tensors="pt")
            loss = model(**x, labels=torch.tensor([e["label"] for e in b])).loss
            loss.backward(); opt.step(); opt.zero_grad()
        f1 = scores([e["label"] for e in dev], predict(model, tok, dev))[0]
        log.setdefault("epochs", []).append({"epoch": epoch + 1, "dev_macro_f1": f1})
        print("epoch", epoch + 1, "dev macro-F1:", round(f1, 3))
        if f1 > best:
            best = f1; model.save_pretrained(OUT); tok.save_pretrained(OUT)
    model = AutoModelForSequenceClassification.from_pretrained(OUT)
    report("fine_tuned")
    json.dump(log, open(OUT / "log.json", "w"), indent=1)
