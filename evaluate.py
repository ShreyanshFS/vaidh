from core import *
from ranker import rank

def load(f):
    return [json.loads(l) for l in open(DATA/'evaluation'/(f+'.jsonl'),encoding='utf8')]

def cases():
    
    pq=petition_question(read_pdf(DATA/'matters/matter-a/petition.pdf')[0])
    assert pq
    for r in load('retrieval_queries'):
        q=pq if r['input_type']=='petition' else r['question']
        yield r['query_id'],q,dict(court=r.get('court'),date_to=r.get('decision_date_to'),kind=r.get('document_type'))

def metrics(hits,refs):
    def match(h,r):
        return (h['doc']['document_id']==r['document_id'] and
                min(h['end'],r['offset_end'])-max(h['start'],r['offset_start'])>=0.5*(r['offset_end']-r['offset_start']))
    ranks=[next((i for i,h in enumerate(hits[:5],1) if match(h,r)),0) for r in refs]
    return [sum(bool(i) for i in ranks)/len(refs),max((1/i for i in ranks if i),default=0)]

def summary(results):
    return {k:dict(zip(['Recall@5','MRR@5'],np.mean([v[k]['scores'] for v in results.values()],axis=0).round(5).tolist())) for k in next(iter(results.values()))}

def record(hits,refs):
    return dict(scores=metrics(hits,refs),order=[[h['doc']['document_id'],h['start'],h['end'],h.get('score')] for h in hits])

if __name__=='__main__':
    lib=Library()
    assert lib.vec is not None,lib.error
    print(len(lib.docs),sum(int(d['word_count']) for d in lib.docs),len(lib.ps))
    models=json.load(open('models.json'))
    refs={r['query_id']:r['relevant_passages'] for r in load('retrieval_reference_passages')}
    results={}
    for i,q,f in cases():
        orders={m:lib.search(q,m,20,**f) for m in ['sparse','dense','hybrid']}
        for c,m in models['runs'].items():
            orders['C='+c]=rank(q,orders['hybrid'],m['weights'])
        results[i]={m:record(h,refs[i]) for m,h in orders.items()}
        print(i,[r['scores'][0] for r in results[i].values()])
    print(summary(results))
    json.dump(dict(means=summary(results),results=results),open('scores.json','w'),indent=2)
