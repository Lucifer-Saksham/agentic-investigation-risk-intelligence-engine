"""Retrieve actual local risk evidence from a locked, trusted graph fit."""
from pathlib import Path
import hashlib,json
import duckdb,joblib,numpy as np
from airie.data import DB,SPLIT

class Risk:
    def __init__(self,root):
        root=Path(root).resolve()
        if not root.is_relative_to(Path('artifacts/fits').resolve()):
            raise ValueError("Expected trusted local fit")
        config=json.loads((root/'selected.json').read_text())
        if config!=dict(method='graph',leaves=31,child=200):
            raise ValueError('Unexpected model choice')
        path=root/'graph-17-31-200.joblib'
        meta=json.loads(path.with_suffix('.json').read_text())
        with path.open('rb') as f:
            self.sha=hashlib.file_digest(f,'sha256').hexdigest()
        if self.sha!=meta['sha256']:
            raise ValueError('Invalid checkpoint')
        for key in ['configs/split.json','data/base.parquet','data/graph.parquet','configs/mac.lock']:
            with Path(key).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=meta['inputs'][key]:
                    raise ValueError('Feature or protocol mismatch')
        self.bundle=joblib.load(path)
        self.db=duckdb.connect(str(DB),read_only=True)
        self.db.execute("set threads=3")
        if self.db.execute('select digest from provenance').fetchone()[0]!=SPLIT['sha256']:
            raise ValueError('Incorrect ledger')

    def get(self,edge_id,cutoff):
        if type(edge_id)!=int or edge_id<1:
            raise ValueError("Invalid transaction")
        result=self.db.execute("""select * from 'data/base.parquet' join 'data/graph.parquet' using(id)
                where id=? and ts<=?""",[edge_id,cutoff])
        row=result.fetchone()
        if row is None:
            raise LookupError('Unavailable at cutoff')
        r=dict(zip([col[0] for col in result.description],row))
        prep=self.bundle['prep']
        numeric=[np.log1p(float(r[k])) for k in prep['numeric']]
        onehot=prep['encoder'].transform([[r[k] for k in ('pc','rc','fmt')]])[0]
        x=np.array([numeric+onehot.tolist()],dtype=np.float32)
        booster=self.bundle['model']
        margin=booster.predict(x,raw_score=True,num_threads=1)
        contrib=booster.predict(x,pred_contrib=True,num_threads=1)[0]
        if not np.isclose(contrib.sum(),margin[0],atol=1e-7):
            raise ValueError("Contribution mismatch")
        score=float(self.bundle['calibration'].predict_proba(margin[:,None])[0,1])
        if not 0<=score<=1:
            raise ValueError("Nonfinite risk")
        return dict(id=f"risk/{self.sha}/{SPLIT['sha256']}/{edge_id}",kind="prediction",
            retrospective=str(r['ts'])<=SPLIT['blocks']['calibration']['end'],
            probability=score,margin=float(margin[0]),time=str(r['ts']),
            contributions=dict(zip(prep['names']+['bias'],contrib.tolist())))
