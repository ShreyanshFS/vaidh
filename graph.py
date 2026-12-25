from core import *

def build():
    edges=[]
    patterns={
        'Contract Act section 74':r'(?:section|s\.)\s*74\s+of the (?:Indian )?Contract Act\b',
        'Arbitration and Conciliation Act 1996 section 11':r'section 11 of the Arbitration (?:&|and) Conciliation Act, 1996',
        'Arbitration and Conciliation Act 1996 section 7':r'section 7 Arbitration and Conciliation Act, 1996'}
    for d in map(json.loads,open(DATA/'clean_corpus/documents.jsonl',encoding='utf8')):
        t=d['text']
        for node,rx in patterns.items():
            heading={'Contract Act section 74':('statute-contract-extract','74. Compensation for breach'),
                     'Arbitration and Conciliation Act 1996 section 7':('statute-arbitration-extract','7. Arbitration agreement')}.get(node)
            defines=heading and d['document_id']==heading[0]
            m=re.search(re.escape(heading[1]) if defines else rx,t,re.I)
            if m:
                a=max(0,m.start()-90)
                edges.append(dict(id=d['document_id'],node=node,relation='defines' if defines else 'mentions',
                                  start=a,anchor=m.start(),support=t[a:m.end()+190]))
    print([(e['id'],e['node']) for e in edges])
    assert 10<=len(set(e['id'] for e in edges))<=15
    json.dump(edges,open('links.json','w'),indent=2)

if __name__=='__main__':
    build()

def follow(lib,q,hits,filters):
    edges=[e for e in json.load(open('links.json')) if any(
        d['document_id']==e['id'] and lib.allowed(d,**filters) for d in lib.docs)]
    seeds={h['doc']['document_id'] for h in hits}
    words={w for w in tok(q) if len(w)>3 or w.isdigit()}
    options=[]
    for src in edges:
        if src['id'] not in seeds: continue
        for dst in edges:
            if src['node']!=dst['node'] or src==dst: continue
            for p in lib.ps:
                if p['doc']['document_id']==dst['id'] and p['start']<=dst['anchor']<p['end']:
                    overlap=len(words.intersection(tok(p['text'])))
                    if overlap>=2:
                        options.append((overlap,src,dst,p))
    if not options:
        return hits,{'reason':'No other permitted source with a shared section and at least two matching terms.'}
    _,src,dst,p=max(options,key=lambda item:item[0])
    order=[p]+[h for h in hits if h!=p]
    return order[:5],dict(source=src,target=dst,retrieved=p['text'],start=p['start'])

def experiment():
    from evaluate import cases
    lib=Library()
    assert lib.vec is not None
    out={}
    for i,q,f in cases():
        if i not in ['Q01','Q02','Q09']: continue
        hits=lib.search(q,'hybrid',**f)
        linked,path=follow(lib,q,hits,f)
        item=dict(question=q,filters=f,path=path)
        for name,order in [('off',hits),('on',linked)]:
            assert all(lib.allowed(h['doc'],**f) for h in order)
            item[name]=dict(answer=answer(q,order),hits=[dict(document_id=h['doc']['document_id'],
                start=h['start'],end=h['end'],text=h['text']) for h in order])
        print(i,path.get('reason') or path['target']['id'],[idx for _,idx in item['on']['answer']])
        out[i]=item
    json.dump(out,open('paths.json','w'),indent=2)
