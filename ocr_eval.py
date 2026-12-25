from core import *
import unicodedata

def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        new=[i]
        for j,y in enumerate(b,1):
            new.append(min(row[j]+1,new[-1]+1,row[j-1]+(x!=y)))
        row=new
    return row[-1]

def normal(t):
    return flat(unicodedata.normalize("NFC",t))

out=[]
for r in map(json.loads,open(DATA/'references/ocr_ground_truth.jsonl',encoding='utf8')):
    p,page,lang=samples()[pathlib.Path(r['path']).name]
    t,how=read_pdf(p,page,lang,True)
    ref=normal(r['reference_text'])
    n=distance(normal(t),ref)
    out.append(dict(**r,output=t,edits=n,characters=len(ref),cer=n/len(ref)))
    print(lang,n,len(ref),n/len(ref),t)
json.dump(out,open('ocr.json','w',encoding='utf8'),ensure_ascii=False,indent=2)
