"""Retrieve actual local risk evidence from a locked, trusted graph fit."""
from pathlib import Path
import hashlib,json
import duckdb,joblib,numpy as np
from airie.data import DB,SPLIT
from airie.artifacts import contained,verified_file,sha256

class Risk:
    @classmethod
    def from_config(cls,config):
        model=config['risk_model']
        root=contained('.',model['fit_directory'])
        if not root.is_relative_to(Path('artifacts/fits').resolve()):
            raise ValueError('Configured fit is outside trusted fit directory')
        selection=json.loads((root/'selected.json').read_text())
        if (not isinstance(model.get('checkpoint'),str) or Path(model['checkpoint']).name!=model['checkpoint']
                or not isinstance(model.get('selection'),dict) or selection!=model['selection']
                or selection.get('method') not in ('graph','tabular')
                or type(selection.get('leaves')) is not int or type(selection.get('child')) is not int):
            raise ValueError('Configured model selection mismatch')
        checkpoint=verified_file(root,model['checkpoint'],model['sha256'])
        meta=json.loads(checkpoint.with_suffix('.json').read_text())
        expected_id=checkpoint.stem
        if (meta.get('sha256')!=model['sha256'] or meta.get('id')!=expected_id
                or meta.get('graph') is not (selection['method']=='graph')):
            raise ValueError('Checkpoint manifest mismatch')
        for name in ('configs/split.json','configs/mac.lock','data/base.parquet',
                     'data/labels.parquet','data/graph.parquet'):
            if meta.get('inputs',{}).get(name)!=sha256(name):
                raise ValueError('Checkpoint feature or dataset provenance mismatch')
        provenance=model.get('provenance')
        if provenance is not None:
            if (not isinstance(provenance,dict) or provenance.get('model_id')!=expected_id
                    or provenance.get('training_inputs')!={name:meta['inputs'][name] for name in (
                        'configs/split.json','configs/mac.lock','data/base.parquet',
                        'data/labels.parquet','data/graph.parquet')}
                    or provenance.get('calibration')!='embedded-in-checkpoint'):
                raise ValueError('Runtime provenance does not match checkpoint manifest')
        return cls(root,checkpoint,meta,selection)

    def __init__(self,root,checkpoint=None,meta=None,selection=None):
        root=Path(root).resolve()
        if not root.is_relative_to(Path('artifacts/fits').resolve()):
            raise ValueError("Expected trusted local fit")
        config=json.loads((root/'selected.json').read_text())
        if (selection is not None and config!=selection) or config.get('method') not in ('graph','tabular'):
            raise ValueError('Unexpected model choice')
        if checkpoint is None:
            raise ValueError('Use Risk.from_config with an explicit checkpoint manifest')
        path=Path(checkpoint)
        meta=meta or json.loads(path.with_suffix('.json').read_text())
        with path.open('rb') as f:
            self.sha=hashlib.file_digest(f,'sha256').hexdigest()
        if self.sha!=meta['sha256']:
            raise ValueError('Invalid checkpoint')
        for key in ['configs/split.json','data/base.parquet','data/graph.parquet','configs/mac.lock']:
            with Path(key).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=meta['inputs'][key]:
                    raise ValueError('Feature or protocol mismatch')
        self.bundle=joblib.load(path)
        if (not isinstance(self.bundle,dict) or self.bundle.get('method')!=config['method']
                or not callable(getattr(self.bundle.get('model'),'predict',None))
                or not callable(getattr(self.bundle.get('model'),'num_feature',None))
                or not callable(getattr(self.bundle.get('calibration'),'predict_proba',None))):
            raise ValueError('Incompatible risk checkpoint')
        prep=self.bundle.get('prep')
        if (not isinstance(prep,dict) or not isinstance(prep.get('numeric'),list)
                or not isinstance(prep.get('names'),list)
                or self.bundle['model'].num_feature()!=len(prep['names'])):
            raise ValueError('Incompatible risk feature schema')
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
