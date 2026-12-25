from evaluate import *
import psutil,time,statistics,platform
lib=Library(False)
tests=list(cases())
refs={r['query_id']:r['relevant_passages'] for r in load('retrieval_reference_passages')}
process=psutil.Process()
baseline={}
runs={}
for iteration in range(4):
    for cache in ([False,True] if iteration%2==0 else [True,False]):
        log=runs.setdefault(str(cache),dict(ms=[],rss=[],recall=[]))
        for i,q,f in tests:
            start=time.perf_counter()
            hits=lib.search(q,'sparse',cache=cache,**f)
            log['ms'].append((time.perf_counter()-start)*1000)
            log['rss'].append(process.memory_info().rss/2**20)
            log['recall'].append(metrics(hits,refs[i])[0])
            ids=[(h['doc']['document_id'],h['start']) for h in hits]
            assert baseline.setdefault(i,ids)==ids
table=[dict(cache=k,requests=len(v['ms']),mean_ms=round(statistics.mean(v['ms']),2),
            max_sampled_MiB=round(max(v['rss']),2),recall=statistics.mean(v['recall'])) for k,v in runs.items()]
print(table,platform.processor(),failure_demo())
json.dump(dict(table=table,raw=runs,cpu=platform.processor()),open('timing.json','w'),indent=2)
