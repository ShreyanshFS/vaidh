import json,re,math
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

def features(q,p):
    words=lambda t:[w for w in re.findall(r'\w+',t.lower()) if w not in ENGLISH_STOP_WORDS]
    a,b=words(q),words(p)
    shared=set(a)&set(b)
    grams=lambda t:set(zip(t,t[1:]))
    return [len(shared)/max(len(set(a)),1),len(grams(a)&grams(b))/max(len(grams(a)),1),
            sum(len(w)>=6 for w in shared)/max(len(a),1),
            len(shared)/math.sqrt(max(len(a)*len(b),1))]

def rank(q,hits,weights):
    scored=[dict(h,score=float(np.dot(features(q,h['text'])+[1],weights))) for h in hits]
    return sorted(scored,key=lambda h:-h['score'])

if __name__=='__main__':
    rows=list(map(json.loads,open('pairs.jsonl',encoding='utf8')))
    split=json.load(open('split.json'))
    fit,dev=[[r for r in rows if r['case_family_id'] in split[k]] for k in ('fit','validation')]
    assert len(fit)==36 and len(dev)==24 and not set(split['fit'])&set(split['validation'])
    def train(data,c):
        m=LogisticRegression(C=c).fit([features(r['question'],r['passage']) for r in data],[r['label'] for r in data])
        return m.coef_[0].tolist()+m.intercept_.tolist()
    logs={}
    for c in [0.1,10]:
        w=train(fit,c)
        rr=[]
        for q in sorted(set(r['question'] for r in dev)):
            pool=[dict(text=r['passage'],label=r['label']) for r in dev if r['question']==q]
            order=rank(q,sorted(pool,key=lambda h:h['text']),w)
            rr.append(next((1/i for i,h in enumerate(order[:5],1) if h['label']),0))
        logs[str(c)]=dict(rr=rr,mrr=sum(rr)/len(rr),validation_weights=w)
    best=max(logs,key=lambda c:logs[c]['mrr']) # smaller C on ties
    for c in logs: logs[c]['weights']=train(rows,float(c))
    json.dump(dict(preferred=best,runs=logs),open('models.json','w'),indent=2)
    print(best,[l['mrr'] for l in logs.values()])
