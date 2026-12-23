"""Descriptive E6 scores. Report all attempts, including malformed responses."""
from pathlib import Path
import json,math,sys
from experiments.retrieve import cases

def summarize(folder):
    _,gold=cases('development')
    rows=[]
    for key in gold:
        p=folder/(key['id']+'.json')
        if not p.exists():
            continue
        row=json.loads(p.read_text())
        assert row['id']==key['id']
        row['family']=key['family']
        rows.append(row)
    def summary(items):
        def total(field):
            return sum(r['score'][field] for r in items)
        def ratio(n,d):
            return n/d if d else None
        def quantile(q):
            return sorted(r['seconds'] for r in items)[math.ceil(len(items)*q)-1]
        return dict(n=len(items),completed=total('ok'),errors=sum('error' in r for r in items),
            emitted=total('emitted'),unsupported=total('bad'),unsupported_rate=ratio(total('bad'),total('emitted')),
            cited=total('links'),correct=total('correct'),citation_precision=ratio(total('correct'),total('links')),
            p50=quantile(.5),p95=quantile(.95),recorded_tokens=sum(r.get('tokens',0) for r in items))
    if rows:
        print(folder.name,summary(rows))
        eligible=[r for r in rows if r['family']!='gap']
        if eligible:
            print('excluding gap',summary(eligible))
        if len(rows)==100:
            for family in sorted({r['family'] for r in rows}):
                print(family,summary([r for r in rows if r['family']==family]))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        summarize(Path(arg))
