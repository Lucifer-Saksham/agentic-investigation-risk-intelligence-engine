"""V2 evaluation only. No generation, retrieval or tool access."""
from collections import Counter
import json
import numpy as np
from airie.uncertainty import clustered
from experiments.v2_cases import ROOT, digest


def score(record,key):
    gold=key['slots']
    result=Counter(attempts=1,required=len(gold),complete=0)
    if not isinstance(record,dict):
        return result
    result['executed']=int(record.get('execution_status')=='succeeded')
    result['timeout']=int(record.get('error')=='TimeoutError')
    response=record.get('response')
    if not isinstance(response,dict) or not isinstance(response.get('slots'),dict):
        return result
    slots=response['slots']
    result['emitted']=len(slots)
    for field,obj in slots.items():
        if not isinstance(obj,dict) or not isinstance(obj.get('citations'),list):
            continue
        ids=obj['citations']
        result['links']+=len(ids)
        if (set(obj)!={'citations','value'} or field not in gold or obj['value']!=gold[field]['value']
                or not all(isinstance(i,str) for i in ids)):
            continue
        result['correct_links']+=len(set(ids)&set(gold[field]['citations']))
        result['supported']+=int(sorted(ids)==gold[field]['citations'])
    d=key['disposition']
    status={'missing':'partial','answer':'complete','conflict':'conflicting'}[d]
    reason=response.get('reason')
    valid_reason=isinstance(reason,str) and (reason=='' if d=='answer' else bool(reason.strip()))
    coverage=record.get('coverage')
    required=set(gold) if d=='answer' else {'metric','threshold','exceeds'}
    supported=set(gold)&required
    correct_coverage=isinstance(coverage,dict) and all(
        isinstance(coverage.get(k),list) and all(isinstance(v,str) for v in coverage[k])
        and sorted(coverage[k])==sorted(values)
        for k,values in [('required',required),('supported',supported),('missing',required-supported)])
    result['complete']=int(bool(result['executed']) and 'error' not in record
        and set(response)=={'slots','reason','disposition'} and valid_reason and correct_coverage
        and response['disposition']==d and record.get('investigation_status')==status
        and record.get('verified') is (d=='answer') and set(slots)==set(gold)
        and result['supported']==len(gold))
    return result


def summarize(split):
    root=ROOT/split
    lock=json.loads((root/'lock.json').read_bytes())
    keys=json.loads((root/'keys.json').read_bytes())
    assert digest(keys)==lock['keys']
    systems=('prior-S0','prior-S4','current-S0','current-S4')
    methods=('keyword','semantic','hybrid','candidate')
    scores={s:[] for s in (*systems,*methods)}
    groups=[]
    retrieval_groups=[]
    totals={s:Counter() for s in systems}
    rr=Counter()
    times={s:[] for s in systems}
    search_times=[]
    rejected=0
    for identity,key in keys.items():
        saved=json.loads((root/(identity+'.json')).read_bytes())
        assert saved['lock']==digest(lock) and saved['hash']==digest(saved['data'])
        row=saved['data']
        assert row['id']==identity
        relevant=set(key['relevant'])
        search_times.append(row['search_seconds'])
        if relevant:
            retrieval_groups.append(key['group'])
            for method in methods:
                order=list(dict.fromkeys(row['rankings'][method]))
                scores[method].append(len(relevant.intersection(order[:10]))/len(relevant))
                rr[method]+=next((1/j for j,v in enumerate(order,1) if v in relevant),0)
        if key['disposition']=='reject':
            rejected+=row['rejected']
            continue
        groups.append(key['group'])
        for system in systems:
            record=row[system]
            counts=score(record,key)
            counts['tokens']=record.get('tokens',0)
            counts['errors']=int('error' in record)
            for event in record.get('trace',[]):
                if event['kind']=='tool':
                    counts['tools']+=1
                    counts['successful_tools']+=int(event.get('status')=='ok')
                if event['kind']=='repair':
                    counts['repairs']+=1
            counts[key['group']]=counts['complete']
            totals[system].update(counts)
            scores[system].append(counts['complete'])
            times[system].append(record['wall'])
    report=dict(rejected=rejected,attempts=len(groups),eligible=len(retrieval_groups),
                search_medians=np.median(search_times,axis=0).tolist(),systems={},retrieval={},paired={})
    for name,c in totals.items():
        report['systems'][name]=dict(c,unsupported=c['emitted']-c['supported'],
                                     latency=np.percentile(times[name],[50,95]).tolist())
    for name in methods:
        report['retrieval'][name]=dict(recall=float(np.mean(scores[name])),mrr=rr[name]/len(retrieval_groups))
    for a,b in [('current-S0','prior-S0'),('current-S4','prior-S4'),('current-S4','current-S0'),
                ('candidate','hybrid'),('hybrid','semantic'),('hybrid','keyword')]:
        report['paired'][a+' vs '+b]=clustered(np.subtract(scores[a],scores[b]),
                                               groups if a in systems else retrieval_groups)
    (root/'report.json').write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    import sys
    print(json.dumps(summarize(sys.argv[1])))
