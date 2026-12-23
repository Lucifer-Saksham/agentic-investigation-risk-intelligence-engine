"""Measure retrieval separately from generation on only the requested partition."""
from airie.retrieval import Encoder,Index
from pathlib import Path
import json,sys,time

def cases(part):
    base=Path('artifacts/benchmark')
    for folder in ('inputs','keys'):
        yield [json.loads(line) for line in (base/folder/(part+'.jsonl')).read_text().splitlines()]

def run(part):
    encoder=Encoder()
    rows=[]
    for case,key in zip(*cases(part),strict=True):
        assert case['id']==key['id']
        ids={k for s in key['slots'].values() for k in s['citations']}-{case['anchor']['id']}
        idx=Index(encoder,case['records']+case['policies'])
        start=time.monotonic()
        rankings=idx.rank(case['objective'])
        row=dict(id=case['id'],family=key['family'],seconds=time.monotonic()-start,rankings=rankings)
        if ids:
            for method,order in rankings.items():
                row[method]=dict(recall=len(ids.intersection(order[:10]))/len(ids),
                    rr=next((1/i for i,item in enumerate(order,1) if item in ids),0))
        rows.append(row)
    for method in rankings:
        values=[r[method] for r in rows if method in r]
        print(method,len(values),{k:sum(v[k] for v in values)/len(values) for k in ('recall','rr')})
    with Path(f'artifacts/retrieval-{part}.json').open('x') as out:
        json.dump(rows,out)

if __name__=='__main__':
    run(sys.argv[1])
