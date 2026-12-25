import pymupdf as pdf
import json
doc=pdf.open()
ink=(.09,.18,.26)
teal=(.01,.40,.39)
pale=(.91,.96,.95)
def line(x,y,s,z=11,b=False,color=ink):
    page.insert_text((x,y),s,fontsize=z,fontname='hebo' if b else 'helv',color=color)
def start(num,title,lead):
    global page,y
    page=doc.new_page(width=595,height=842)
    page.draw_rect((0,0,595,8),fill=teal,color=None)
    line(42,44,'VAIDH    /    APPLIED AI                                         TECHNICAL REPORT     0'+str(num)+'  /  02',10,True,teal)
    line(42,87,title,26,True)
    line(42,112,lead,11,True,teal)
    page.draw_line((42,795),(553,795),color=teal)
    line(42,814,'Shreyansh    /    Local CPU evaluation                                           25 December 2026',9)
    y=143
def section(s):
    global y
    line(42,y,s,14,True,teal)
    y+=21
def body(s):
    global y
    row=''
    for w in s.split():
        if pdf.get_text_length(row+' '+w,fontsize=11)>508:
            line(42,y,row)
            y+=15
            row=''
        row=(row+' '+w).strip()
    line(42,y,row)
    y+=29
def table(rows,xs):
    global y
    for i,r in enumerate(rows):
        if i%2==0:page.draw_rect((42,y-14,553,y+6),fill=pale,color=None)
        for x,v in zip(xs,r):line(x,y,v,10.5,i==0)
        y+=21
    y+=12
start(1,'Finding evidence in public law','Sparse search led on recall. Both trained rerankers lowered Hybrid scores.')
section('One library, ten research cases')
body('BM25 and MiniLM indexed 244 records and 1,000,000 words in 6,588 passages. Each window spans up to 1,200 characters with a 900-character stride. Hybrid adds reciprocal ranks with a constant of 60. The same court, date and type filters apply to each method. Missing metadata fails an active filter. Q10 uses the research clause extracted from the petition.')
scores=json.load(open('scores.json'))['means']
table([['Method','Recall@5','MRR@5']]+[[k,format(v['Recall@5'],'.2f'),format(v['MRR@5'],'.2f')] for k,v in zip(['Sparse','Dense','Hybrid','Hybrid + logistic regression, C = 0.1','Hybrid + logistic regression, C = 10'],scores.values())],[52,358,467])
body('A hit must cover at least half a reference span in the same document. Recall counts each reference once. Reciprocal rank uses the first hit in the top five, or zero. Sparse missed Q10. Dense and Hybrid each found one of its two references. Long passages can exceed the encoder limit.')
section('Training and selection')
body('The 60 labelled pairs cover 20 questions in five train families. Each question has a direct answer and two same-case distractors. AI-assisted source review checked the labels. Owner review is pending. The generator screens for public families and copied reference text. Two families supplied eight held-out questions, leaving 36 rows to fit the models.')
body('The models learn from word, bigram, long-word and length-adjusted overlap using binary log loss. Only regularization changed. Both reached 0.9375 validation MRR@5. The tie rule preferred C = 0.1. Both were refit on all 60 pairs and frozen before scoring identical Hybrid pools of up to 20 passages with the graph off. Both recovered Q01 but lost Q07 and Q10. Short training excerpts may reward literal overlap too strongly.')
section('Following section references')
body('Ten records connect through exact mentions and statute headings. In Q01 and Q02 a shared Contract Act section promoted a Maula Bux passage, but neither answer reached its reference span. Q09 allowed only statutes and already had the target first. Mean Recall@5 and MRR@5 both stayed at 0.333 with links off and on. A mention shows no endorsement.')
print(y)
assert y<808
start(2,'Checking private evidence','The corrected reply changes the date. The original remains available for review.')
section('Reading the pages')
body('The viewer processed five client PDFs and four public pages. Matching SHA-256 hashes identified the renamed Hindi statute. The Hindi statute had corrupted selectable text, so its viewer defaults to OCR. Both scan scores use NFC normalization and collapsed whitespace.')
table([['Synthetic scan','Character edits','Error rate'],['English','0 / 318','0.00%'],['Hindi','48 / 307','15.64%']],[52,290,450])
body('Hindi OCR joined words and misread the invoice identifier. Inspect the source image before relying on extracted values. Entity links show nearby text without an image overlay.')
section('Payment accounts and claim decisions')
body('A reports receiving INR 80,000 with no payment date. The reply asserts full payment of INR 480,000. Switching to v2 showed 30 March 2026 and retained the original 28 March citation. The fixed 28 March claim passed C03 and failed C04. The checker scored 7/9 with four supported, four unsupported and one undecided. It accepted C02 incorrectly and left C08 for review. Amount and date matches can mask a difference in meaning.')
section('Meeting roles and client separation')
body('MiniLM pairs each span with the previous span. The earlier training run used 80 meetings and selected epoch 5 on ten dev meetings (0.812 macro-F1). Re-scoring 337 saved predictions across ten public meetings gave 0.047 with the initial 12-class head and 0.827 after fine-tuning. Document status recall was only 0.375 on 16 spans. Per-role counts and scores are in meeting_model/log.json. Cancellation flags still need human review.')
body('The client switch test showed B reporting INR 160,000 paid and blocked A minutes. An invalid PDF returned FileDataError at the open step. Uploaded copies last for one session.')
section('Sparse search on an Intel CPU')
table([['Filter cache','Requests','Mean time','Max sampled RSS','Recall@5'],['Off','40','48.46 ms','300.39 MiB','0.70'],['On','40','45.57 ms','300.38 MiB','0.70']],[50,160,245,337,488])
body('Four alternating passes over ten questions excluded setup. Reusing eligible passage IDs preserved every ranking. Python process memory was nearly unchanged. Scoring all passages still limits growth. An inverted index could reduce that work.')
print(y)
assert y<808
doc.save('report.pdf')
for i,p in enumerate(pdf.open('report.pdf')):
    p.get_pixmap(matrix=pdf.Matrix(.85,.85)).save(f'proof{i}.png')
