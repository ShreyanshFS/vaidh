import json
def rows(p):return [json.loads(l) for l in open("data/"+p+".jsonl",encoding="utf8")]
splits={r["document_id"]:r for r in rows("clean_corpus/splits")}
docs=[d for d in rows("clean_corpus/documents") if splits.get(d['document_id'],{}).get("split")=="train"]
# Opening and closing strings locate verbatim spans even across newlines.
groups={
0:"""The respondent was appointed|High Court of Nabha.|When did the Registrar appoint the respondent as Nazir?|appointment and start date
Subsequently, the Nabha|Punjab State.|Which states absorbed the court in successive mergers?|court merger sequence
Disciplinary action for|against the respondent.|What misconduct triggered disciplinary action against the respondent?|unauthorised absence
At that time he voluntarily|retire voluntarily.|To whom did the respondent send his voluntary retirement request?|letter addressed to the Sub-Judge""",
1:"""This appeal by special|Nil of 1993|When was the Allahabad High Court order under appeal issued?|date of the appealed order
Pursuant to our direction|same ourselves.|Which constitutional article was used to withdraw the writ petition?|Article 139A transfer
Whether advocates|that behalf?|What pressure tactic by advocates was questioned?|strike by lawyers
Until further orders|U.P. Sales Tax Act.|Which sales tax official did the interim order restrain by name?|Satti Din restraint""",
3:"""Appellant, an employee|Calcutta High Court|Who was sued by the former insurance employee in Calcutta?|LIC as defendant
claiming that the purported|life Insurance Corporation.|What employment status did the appellant claim after vesting?|continued corporate service
He further claimed|subsequent period.|What financial dues did the employee seek before and after vesting?|rent arrears and subsequent salary
The Calcutta High Court split|earlier liabilities or not.|Which rule governed tribunal jurisdiction over successor liabilities?|Rule 12-A and earlier liabilities""",
4:"""P executed a sale deed|same day.|What property was sold by P to D?|house conveyed
On coming to know|February 2, 1946.|When did the appellant make the preemption demand?|date of talab
The deed was copied|of the Registration Act.|Which act of the Registrar completed registration under section 61?|copying into books
The appellant contended|date of its execution.|Why did the appellant argue for completion on execution under section 47?|argument about retrospective operation""",
5:"""27.5.2004 of Allahabad|506 IPC.|Which IPC sections appear in the May 2004 bail order description?|criminal charges
This order was challenged|2551 of 2003.|What petition number did Sompal Singh use to challenge bail in 2003?|special leave petition number
At least three flaws|of the High Court.|What did the High Court overlook about the co-accused in deciding bail?|denial of bail to co-accused
The order dated 30.5.2003|of hearing.|Who had to be heard on reconsideration of bail?|complainant and State hearing"""}
refs=[r for x in rows('evaluation/retrieval_reference_passages') for r in x['relevant_passages']]
norm=lambda t:' '.join(t.lower().split())
out=[]; md=['# Relevance review','1 answers the question. 0 covers a different issue in the same dispute. Offsets exclude the end.']
for idx,lines in groups.items():
 d=docs[idx]; t=d['text']; did=d['document_id']; family=splits[did]['case_family_id']
 assert all(r['document_id']!=did and splits.get(r['document_id'],{}).get('case_family_id')!=family for r in refs)
 spans=[]
 for line in lines.splitlines():
    start,end,q,topic=line.split('|')
    a=t.index(start); b=t.index(end,a)+len(end)
    assert b-a<500
    quote=norm(t[a:b])
    for r in refs:
        ref=norm(r['exact_text'])
        assert ref not in quote and quote not in ref and not any(quote[j:j+70] in ref for j in range(len(quote)-69))
    spans.append((a,b,q,topic))
 for i,(_,_,q,topic) in enumerate(spans):
    qid=f"T{len(out)//3+1:02}"
    md.append(f"## {qid} | {q}\n\n{family} / {did}")
    for j in range(3):
        a,b,_,other=spans[(i+j)%4]
        reason=("Gives "+topic if not j else "Only covers "+other+". Question asks about "+topic)
        out.append(dict(question_id=qid,question=q,case_family_id=family,document_id=did,offset_start=a,offset_end=b,passage=t[a:b],label=int(j==0),reason=reason))
        md.append(f"**Row {len(out)} | label {int(j==0)} | {a}-{b}**  {reason}\n\n> "+' '.join(t[a:b].split()))
assert len(set((r['question'],r['passage']) for r in out))==60
assert len(set(r['case_family_id'] for r in out))==5
open('pairs.jsonl','w',encoding='utf8').writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in out)
open('PAIR_REVIEW.md','w',encoding='utf8').write('\n\n'.join(md))
print(len(out))
