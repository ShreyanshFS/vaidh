# Vaidh

A local Streamlit evidence viewer for the supplied fictional matters. Start with the [two-page report](report.pdf) and [60 labelled pairs](PAIR_REVIEW.md). Party statements remain allegations.

## Run locally

Tested on Windows with Python 3.14 and an Intel CPU. No login, GPU or paid API is needed. Copy the student pack's data/ beside app.py, keeping all subfolders. Keep the supplied project JSON outputs, pages/, split.json and meeting_model/ in place. Use PowerShell in the project root.

~~~powershell
python -m pip install -r requirements.txt
python evaluate.py
python -m streamlit run app.py
~~~

A fresh project copy using installed dependencies and cached model/index files took 3.95 seconds for ranker.py, 15.94 for evaluate.py and 17.87 for app_check.py.

The first online run downloads sentence-transformers/all-MiniLM-L6-v2 from Hugging Face. The dense index is automatically built when dense_*.npy is absent. Keep this cache local. After downloading, set $env:HF_HUB_OFFLINE="1" to use cached model files. A missing dense model causes the UI to fall back to keyword search and evaluation to stop. Use a fresh directory without the array after changing the encoder. Cold download, first embedding build and full meeting training times were not measured.

PyMuPDF runs Tesseract internally. If tessdata/ is absent, fetch the [Tesseract fast models](https://github.com/tesseract-ocr/tessdata_fast) before OCR.

~~~powershell
New-Item -ItemType Directory -Force tessdata
foreach ($lang in 'eng','hin') {
    Invoke-WebRequest -Uri "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/$lang.traineddata" -OutFile "tessdata/$lang.traineddata"
}
~~~

## Reproduce the experiments

Run in this order to rebuild outputs. Training replaces local checkpoints. Read the numbered pair review before re-labelling. Edit pairs.py to persist changes, then rerun the ranking steps. Keep the family assignment in split.json consistent.

~~~powershell
python pairs.py
python ranker.py
python evaluate.py
python graph.py
python -c "from graph import experiment; experiment()"
python graph_eval.py
python ocr_eval.py
python benchmark.py
python meeting.py
python app_check.py
~~~

Skip meeting.py when using the saved model. To check actual navigation, install Playwright with `python -m pip install playwright` and run `python browser_check.py` with Google Chrome installed and port 8591 free. Both app checks assume cached models.

* **Search.** core.py indexes 244 records and 1,000,000 words as 6,588 overlapping 1,200-character passages, stride 900. BM25 and normalized MiniLM use the same spans. Hybrid adds 1/(60 + rank) for each top-100 list. Missing values fail active filters. Evaluation uses the supplied restrictions and takes Q10 from the petition's whether clause. A hit covers at least half of the same document's reference interval in one passage. Count each reference once. scores.json stores Recall@5 then reciprocal rank, source IDs, half-open offsets and logits where applicable.
* **Training.** pairs.jsonl has 20 questions from five train families, four questions per family. I used AI-assisted reading of the surrounding passages to check one direct answer and two same-case distractors per question. The same passage can serve different questions. Owner review remains pending. pairs.py checks splits, source boundaries, public IDs and families, and normalized reference copying including 70-character runs. Paraphrased leakage could escape this check. Public references only check exclusion and score predictions.
* **Ranking.** [Logistic regression](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression) minimizes regularized binary log loss using content-word, bigram, long-word and length-adjusted overlap. Hold out the last two families before fitting (36 fit rows, 24 validation rows). Rank the three labelled candidates per held-out question. The ablation tied at 0.9375 validation MRR@5. C=0.1 won the tie-break because it was tested first. Validation covered eight questions. Refit both on 60 rows and save weights and intercepts in models.json before evaluation. Each gets identical Hybrid top-20 candidates with graph disabled.

|Ten cases|Recall@5|MRR@5|
|---|---:|---:|
|Sparse|0.70|0.65|
|Dense|0.65|0.50|
|Hybrid|0.65|0.65|
|Preferred C=0.1|0.60|0.50|
|C=10|0.60|0.50|

Dense Recall@5 rose from 0.60 to 0.65 only because Q10's wording changed. With the same index and filters, the petition wording raised Q10 recall from 0 to 0.50. Q01 through Q09 were unchanged.

Both trained models gained Q01 and lost Q07 and the partial Q10 hit. Short training examples differ from search windows. Dense inputs can truncate. Keep Hybrid as the default.

* **Graph.** links.json contains exact supporting text for ten public IDs selected by explicit Contract Act and arbitration section references or headings. Names alone never merge records. A mention implies no endorsement. Follow a shared section from a top-five source to a different allowed record, promote the anchor passage with most matching content terms (minimum two), then use the ordinary extractive answer. Inspect paths.json and graph_scores.json. Q01 and Q02 promoted a Maula Bux passage without reaching the required spans. Q09 already ranked its statute first and had no other eligible neighbour. Both means were 0.333 for both metrics.
* **OCR.** ocr.json keeps originals and predictions. Normalize NFC and collapse whitespace on both sides. Edit distance divided by reference length gave 0/318 English and 48/307 Hindi. Hindi OCR misread the invoice ID and lost spaces between words. Both amounts and the negations were preserved.
* **Meetings.** meeting.py uses the current span plus previous span, up to 128 tokens, a random 12-way head on MiniLM, then full fine-tuning with AdamW, learning rate 0.00005, batch 16 and eight epochs. Use 80 train meetings, ten dev and ten public evaluation meetings. Best dev was epoch 5 (0.812). meeting_model/log.json stores per-class metrics and 337 predictions per version. Re-scoring these saved predictions gave 0.047 and 0.827 macro-F1, averaging class F1 rounded to three decimals. The current review did not retrain this model.
* **Performance.** timing.json records four alternating passes per setting over ten Sparse queries, excluding setup. Mean 48.46 to 45.57 ms, maximum sampled Python RSS 300.39 to 300.38 MiB, identical ordered hits and recall 0.70. Keep the small public filter cache. RAM differences are negligible. BM25 still scores every passage. A larger collection would benefit from an inverted index. A GPU could speed encoding but would leave Python filtering and sorting on CPU.

## Demo and reset

1. In Documents compare the original page with extracted text. Select the four shared samples. Upload statute_contract_source_hi_duplicate.pdf to see the same SHA-256. A different upload stays in this client session. The supplied response versions keep distinct names.
2. Use the petition button in Search, then choose Hybrid + reranker. Inspect Ranking experiments and Graph experiment. The graph panel replays the measured public cases. Expand ranked sources to see passages and download full text or mapped statute PDFs.
3. In Compare payments switch v1 to v2. Open Original citation to retain 28 March beside 30 March. The petition date remains missing. Claim checks produced four supported, four unsupported and one needs review. Accuracy was 7/9. C03 and C04 changed from supported to unsupported. C02 was falsely accepted and C08 undecided.
4. Open Minutes for A and inspect the transcript in each expander. Switch to B and inspect private_note.pdf for its own account of INR 160,000 paid. Diagnostics simulates a broken PDF and shows the failing step. Refresh the browser for a fresh session and original reply. Restart Streamlit after regenerating files.

## Unfinished work and assistance

Uploads are session-only. Comparisons use named pack files. Entity links show text context without drawing boxes. Rules miss names and unfamiliar wording. The petition needs an explicit issue clause. Answers can include sentence fragments and lack systematic counter-evidence selection. Typed search lacks interactive benchmark filters. Graph experiments are limited to three saved cases. Minutes open separately, owner and deadline rules are narrow, and cancellation warnings do not fully reconcile changed actions. The client selector is a demo boundary without authentication. No production privacy claim is made.

Claude drafted earlier code. Codex/Astra helped develop, test, label, train, evaluate and document the project. Reused software includes Streamlit, PyMuPDF, Tesseract, rank-bm25, NumPy, PyTorch, Transformers, Sentence Transformers, scikit-learn, psutil and Playwright. The owner must review the labels, prepare the video and handwritten answers, and handle packaging and submission.
