"""Select the local runtime from complete development attempts only."""
from experiments.retrieve import cases
from experiments.compare import score
from pathlib import Path
import hashlib,json,sys
import numpy as np

def evaluate(folder):
    inputs,gold=cases('development')
    results={}
    for index in [1,2]:
        root=folder/str(index)
        rows=[]
        for c,k in zip(inputs,gold,strict=True):
            row=json.loads((root/(k['id']+'.json')).read_text())
            if row['id']!=k['id'] or row['score']!=score(row,k):
                raise ValueError('Attempt mismatch')
            if hashlib.sha256(json.dumps(row['manifest']).encode()).hexdigest()!=folder.name:
                raise ValueError('Harness mismatch')
            row['family']=k['family']
            rows.append(row)
        results[index]=rows
    return results

def summarize(rows):
    def total(k):
        return sum(r['score'][k] for r in rows)
    def avg(k):
        values=[step['timing'][k] for r in rows for step in r.get('trace',[]) if k in step['timing']]
        return float(np.mean(values)) if values else None
    return dict(n=len(rows),completion=total('ok')/len(rows),unsupported=total('bad')/total('emitted'),
        schema=sum('response' in r for r in rows)/len(rows),links=total('links'),prec=total('correct')/total('links'),
        p95=float(np.quantile([r['seconds'] for r in rows],.95,method='inverted_cdf')),
        mean_prompt_rate=avg('prompt_per_second'),mean_decode_rate=avg('predicted_per_second'))

def select(results):
    a,b=results[1],results[2]
    return 1 if a['completion']>=b['completion']-.02 and a['unsupported']<=b['unsupported'] else 2

if __name__=='__main__':
    folder=Path(sys.argv[1])
    raw=evaluate(folder)
    report={}
    for name,exclude in [('full',None),('excluding_gap','gap')]:
        results={i:summarize([r for r in rows if r['family']!=exclude]) for i,rows in raw.items()}
        report[name]=dict(results=results,choice=select(results))
    print(json.dumps(report,indent=2))
    (folder/'choice.json').write_text(json.dumps(report,indent=2))
