"""Restore each fit and independently check validation AP and raw contributions."""
from airie.train import load,digest,predict
from airie.metrics import report
from pathlib import Path
import numpy as np,json,joblib,duckdb,sys

root=Path(sys.argv[1])
X,y,(n,m,end),prep=load(json.loads((next(root.glob('*.joblib')).with_suffix('.json')).read_text())['graph'])
rows=duckdb.sql(f"select id,epoch(ts)//86400 as daynum from 'data/base.parquet' order by ts,id limit {m-n} offset {n}").fetchnumpy()
results={}
for path in sorted(root.glob('*.joblib')):
    info=json.loads(path.with_suffix('.json').read_text())
    if info['sha256']!=digest(path):
        raise ValueError('Digest mismatch')
    bundle=joblib.load(path)
    model=bundle['model']
    method=bundle['method']
    raw=predict(method,model,X[n:m],prep)
    p=bundle['calibration'].predict_proba(raw[:,None])[:,1]
    if method in ['tabular','graph']:
        values=model.predict(X[n:n+128],pred_contrib=True,num_threads=3)
        np.testing.assert_allclose(values.sum(1),raw[:128],atol=1e-7)
    stats=report(y[n:m],raw,p,rows['daynum'],rows['id'],bundle['threshold'])
    np.testing.assert_allclose(stats['ap'],info['ap'])
    results[path.stem]=stats
    print(path.stem,stats['ap'],stats['budgets']['50']['recall'])
(root/'development.json').write_text(json.dumps(results,indent=2))
