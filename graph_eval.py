from evaluate import *
refs={r['query_id']:r['relevant_passages'] for r in load('retrieval_reference_passages')}
scores={}
for i,item in json.load(open('paths.json')).items():
    scores[i]={}
    for setting in ['off','on']:
        hits=[dict(h,doc=h) for h in item[setting]['hits']]
        scores[i][setting]=dict(scores=metrics(hits,refs[i]))
result=dict(means=summary(scores),results=scores)
json.dump(result,open('graph_scores.json','w'),indent=2)
print(result)
