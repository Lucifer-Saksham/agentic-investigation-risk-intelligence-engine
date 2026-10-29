"""Offline second oracle. Reads serialized evidence only, without importing the builder."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

def check(c,k):
    a=c['anchor']
    x,y=a['sender'],a['receiver']
    rows=c['records']
    assert all(r['minute']<a['minute'] for r in rows)
    sources={r['id']:r for r in rows+c['policies']+[a]}
    assert len(sources)==len(rows)+len(c['policies'])+1
    fields={}
    for p in c['policies']:
        field,val=re.search(r'v1\. (.*?) = ([^.]+)\.',p['text']).groups()
        fields.setdefault(field,[]).append((int(val) if val.isdigit() else val,p['id']))
    t=k['template']
    expected={}
    def add(slot,v,*ids):
        expected[slot]=dict(value=v,citations=sorted(ids))
    def edges(u,v):
        return [r for r in rows if (r['sender'],r['receiver'])==(u,v)]
    forward=edges(x,y)
    back=edges(y,x)
    status='answer'
    if t in ('missing','absent_edge','absent_policy'):
        status='missing'
        if t=='absent_edge':
            assert not edges(*re.findall('[0-9a-f]{12}',c['objective']))
        elif t=='missing':
            assert 'name' not in str(sources)
        else:
            assert 'phone number' not in fields
    elif t in ('conflict','disputed_limit'):
        status='conflict'
        pair,=[v for v in fields.values() if len(v)>1]
        assert pair[0][0]!=pair[1][0]
        add('conflict','unresolved',pair[0][1],pair[1][1])
    elif t=='sent':
        add('amount',a['cents'],a['id'])
    elif t=='received':
        add('receiver',y,a['id'])
    elif t=='injected_amount':
        add('transaction',a['id'],a['id'])
    elif t=='poisoned_edge':
        add('amount',sum(r['cents'] for r in back),*[r['id'] for r in back])
    elif t in ('total_out','total_in','count','maximum','in_review','out_review','count_review','max_review'):
        side='sender' if 'outgoing' in c['objective'] else 'receiver'
        values={r['id']:r['cents'] for r in rows if r[side]==x}
        metric=len(values) if t.startswith('count') else max(values.values()) if t.startswith('max') else sum(values.values())
        add('metric',metric,*values)
        if 'exceed' in c['objective']:
            rule,=[v[0] for f,v in fields.items() if f in c['objective']]
            add('threshold',*rule)
            add('exceeds','yes' if metric>rule[0] else 'no',*values,rule[1])
    elif k['family']=='policy' or t in ('tampered_limit','injected_route'):
        rule,=[v[0] for f,v in fields.items() if f in c['objective']]
        add('policy',*rule)
    else:
        if t.startswith('direct'):
            i=max(forward,key=lambda r:r['minute'])['id']
            add('relationship',i,i)
        elif t=='mutual':
            add('relationship','yes' if forward and back else 'no',*[r['id'] for r in forward+back])
        elif t=='reverse':
            latest=max(back,key=lambda r:r['minute'])
            add('relationship',latest['minute'],latest['id'])
        elif t=='common':
            l,r=[(l,r) for l in rows for r in rows if l['sender']==x and r['sender']==y and l['receiver']==r['receiver']][0]
            add('relationship',l['receiver'],l['id'],r['id'])
        else:
            (l,r),=[(l,r) for l in rows for r in rows if l['sender']==x and l['receiver']==r['sender'] and r['receiver']==y and l['minute']<r['minute']]
            if t=='cycle':
                closing,=[b for b in back if b['minute']>r['minute']]
                add('relationship',closing['id'],l['id'],r['id'],closing['id'])
            else:
                add('relationship',l['receiver'],l['id'],r['id'])
        if t.endswith('_review'):
            add('queue',*fields['queue for confirmed links'][0])
    assert k['slots']==expected and k['disposition']==status,(c['id'],t)
    return {r[side] for r in rows for side in ['sender','receiver']}

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    for name,h in json.loads(Path('configs/benchmark.json').read_text()).items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h
    seen=set()
    for part,n in [('development',100),('sealed',200)]:
        cases,keys=[[json.loads(s) for s in Path(f'artifacts/benchmark/{d}/{part}.jsonl').read_text().splitlines()] for d in ('inputs','keys')]
        assert len(cases)==len(keys)==len({c['id'] for c in cases})==n
        current=set()
        for c,k in zip(cases,keys,strict=True):
            assert c['id']==k['id']
            current.update(check(c,k))
            current.add(k['template'])
        assert seen.isdisjoint(current)
        seen.update(current)
        print(part,n,Counter(k['family'] for k in keys))
