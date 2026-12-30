"""Aggregate locked results only after all per-case files exist."""
import json
from pathlib import Path
from collections import Counter
import numpy as np
from experiments.sealed import ROOT,SYSTEMS,verify
from experiments.retrieve import cases
from airie.train import digest
from airie.uncertainty import clustered

def assess(record,key):
    # A malformed generation is a failed attempt, not a scorer crash or a free pass.
    if not isinstance(record,dict) or not isinstance(key,dict):
        return Counter(required=0,responses=0,attempts=1,malformed=1)
    res=record.get('response',{})
    expected=key.get('slots',{})
    if not isinstance(res,dict) or not isinstance(expected,dict):
        return Counter(required=len(expected) if isinstance(expected,dict) else 0,
                       responses=0,attempts=1,malformed=1)
    disposition=res.get('disposition')
    got=res.get('slots',{})
    counts=Counter(required=len(expected),responses=int(bool(res)),attempts=1)
    if (not isinstance(got,dict)
            or not isinstance(record.get('trace',[]),list)):
        return Counter(required=len(expected) if isinstance(expected,dict) else 0,
                       responses=0,attempts=1,malformed=1)
    for name,obj in got.items():
        if (not isinstance(obj,dict) or not isinstance(obj.get('citations'),list)
                or not isinstance(obj.get('value'),(str,int,float))):
            counts.update(emitted=1,malformed=1)
            continue
        value=str(obj['value']).strip()
        cites=obj['citations']
        target=expected.get(name)
        match=bool(target and value==str(target['value']))
        gold=target['citations'] if target else []
        support=match and sorted(cites)==sorted(gold)
        counts.update(emitted=int(bool(value)),correct_values=int(match),supported=int(support),
                      links=len(cites),correct_links=len(set(cites)&set(gold))*int(match))
    counts['answered']=int(disposition=='answer')
    counts['missing']=int(key['disposition']=='missing')
    counts['abstained']=int(disposition=='missing' and bool(res.get('reason')) and counts['missing'] and not got)
    complete=(disposition==key['disposition'] and set(got)==set(expected) and
              counts['supported']==len(expected) and (not counts['missing'] or counts['abstained']))
    counts['complete']=int(complete)
    counts['answered_correct']=counts['answered']*int(complete)
    counts['tokens']=sum(s.get('usage',{}).get('completion_tokens',0) for s in record['trace']
                         if isinstance(s,dict) and s.get('kind')=='generation'
                         and isinstance(s.get('usage'),dict)
                         and isinstance(s['usage'].get('completion_tokens',0),int))
    counts['prompt_tokens']=sum(s.get('usage',{}).get('prompt_tokens',0) for s in record['trace']
                                if isinstance(s,dict) and s.get('kind')=='generation'
                                and isinstance(s.get('usage'),dict)
                                and isinstance(s['usage'].get('prompt_tokens',0),int))
    for event in record['trace']:
        if isinstance(event,dict) and event.get('kind')=='tool':
            counts['calls']+=1
            counts['valid']+=int(event.get('args')=={'case':key.get('id')})
            relevant={i for v in expected.values() for i in v['citations']}
            facts=event.get('facts',[])
            counts['useful']+=int(isinstance(facts,list) and any(
                isinstance(f,dict) and isinstance(f.get('ids'),list) and set(f['ids'])&relevant
                for f in facts))
    return counts

def ratio(a,b):
    return a/b if b else None

def summarize(counts,rows):
    c=sum(counts,Counter())
    return dict(raw=dict(c),completion=ratio(c['complete'],c['attempts']),
        supported=ratio(c['supported'],c['emitted']),unsupported=ratio(c['emitted']-c['supported'],c['emitted']),
        precision=ratio(c['correct_links'],c['links']),completeness=ratio(c['supported'],c['required']),
        accuracy=ratio(c['correct_values'],c['required']),selective=ratio(c['answered_correct'],c['answered']),
        coverage=ratio(c['answered'],c['attempts']),abstention=ratio(c['abstained'],c['missing']),
        schema=ratio(c['responses'],c['attempts']),useful=ratio(c['useful'],c['calls']),valid=ratio(c['valid'],c['calls']),
        errors=dict(Counter(r['error'] for r in rows if 'error' in r)),
        latency=np.quantile([r['seconds'] for r in rows],[.5,.95],method='inverted_cdf').tolist())

def main():
    fingerprint=verify()
    _,keys=cases('sealed')
    families=sorted({k['family'] for k in keys})
    summary={}
    completed={}
    for system in (*SYSTEMS,'without_verification'):
        rows=[]
        for k in keys:
            source='S4' if system=='without_verification' else system
            path=ROOT/f'sealed-{source}-0'/(k['id']+'.json')
            if digest(path)!=path.with_suffix('.sha256').read_text():
                raise ValueError('Corrupt output')
            row=json.loads(path.read_text())
            assert row['lock']==fingerprint and row['id']==k['id']
            if system=='without_verification':
                for event in row['trace']:
                    if event['kind']=='verify':
                        row['response']=event['candidate']
            rows.append(row)
        counts=[assess(r,k) for r,k in zip(rows,keys,strict=True)]
        completed[system]=np.array([c['complete'] for c in counts])
        summary[system]=summarize(counts,rows)
        summary[system]['families']={}
        for family in families:
            ix=[i for i,k in enumerate(keys) if k['family']==family]
            summary[system]['families'][family]=summarize([counts[i] for i in ix],[rows[i] for i in ix])
        print(system,summary[system]['completion'],summary[system]['precision'])
    summary['paired']={a+'-'+b:clustered(completed[a]-completed[b],[k['template'] for k in keys])
        for a,b in [('S4','S3'),('S3','S2'),('S4','no_graph'),('S4','without_verification')]}
    stable=[]
    for c in next(cases('development'))[:10]:
        values=[json.loads((ROOT/f'development-S4-{i}'/(c['id']+'.json')).read_text()).get('response',{}).get('disposition') for i in range(3)]
        stable.append(len(set(values))==1 and None not in values)
    summary['stability']=sum(stable)/len(stable)
    (ROOT/'results.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':
    main()
