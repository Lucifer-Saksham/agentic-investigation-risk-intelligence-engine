"""Score locked fits on the forward interval. No fitting here."""
import json,time,resource
from pathlib import Path
import duckdb,joblib,numpy as np
from sklearn.metrics import precision_recall_curve
from threadpoolctl import threadpool_limits
from airie.train import predict,digest
from airie.data import SPLIT,DB
from airie.metrics import report,alerts,operating
from airie.uncertainty import moving

ROOT=Path('artifacts/forward-v1')
BASE=Path('artifacts/fits/18c6a09a462bc7c0b48221e31cfc7087767409d4198d4fb52904abd08963d9fd')
GRAPH=Path('artifacts/fits/25e05cbeffee11290a7e2437b6bf88035ba6b46e9fdeb777afd53bf1db8f692f')
FITS=[(BASE,'rule-17-0-0'),(BASE,'lr-17-0-0')]
for seed in [17,41,73]:
    FITS.extend([(BASE,f'iso-{seed}-0-0'),(BASE,f'tabular-{seed}-31-200'),(GRAPH,f'graph-{seed}-31-200')])

def cached_predictions(path,expected_ids):
    """Load only a correctly aligned, finite score artifact for this exact population."""
    with np.load(path,allow_pickle=False) as saved:
        if set(saved.files)!={'raw','p','ids'}:
            raise ValueError('Unexpected prediction artifact fields')
        ids=saved['ids']
        raw=saved['raw']
        probability=saved['p']
    if (ids.ndim!=1 or not np.array_equal(ids,expected_ids)
            or raw.shape!=(len(expected_ids),) or probability.shape!=(len(expected_ids),)
            or not np.isfinite(raw).all() or not np.isfinite(probability).all()
            or np.any((probability<0)|(probability>1))):
        raise ValueError('Prediction artifact population or alignment mismatch')
    return raw

def forward():
    ROOT.mkdir(exist_ok=True)
    db=duckdb.connect(str(DB),read_only=True)
    db.execute("set threads=2")
    db.execute("set memory_limit='1200MB'")
    train=SPLIT['blocks']['train']['end']
    start=SPLIT['blocks']['sealed']['start']
    db.execute("""create temp table known as
        select src account from edges where ts<=?::timestamp union select dst from edges where ts<=?::timestamp""",[train,train])
    data=db.execute("""select b.*,g.* exclude(id),l.label,
        (e.src in (select account from known) and e.dst in (select account from known)) both_known
        from 'data/base.parquet' b join 'data/graph.parquet' g using(id)
        join 'data/labels.parquet' l using(id) join edges e using(id)
        where b.ts>=?::timestamp order by b.ts,b.id""",[start]).fetchnumpy()
    db.close()
    y=data['label']
    if len(y)!=SPLIT['blocks']['sealed']['rows'] or y.sum()!=SPLIT['blocks']['sealed']['positive']:
        raise ValueError("Incorrect forward population")
    ids=data['id']
    minutes=data['ts'].astype('datetime64[m]').astype(np.int64)
    days=minutes//1440
    tail=data['ts']>=np.datetime64('2022-09-11')
    cohorts=dict(all=np.ones(len(y),bool),both_known=data['both_known'],any_unseen=~data['both_known'],
                 through_sep10=~tail,sparse_tail=tail)
    rankings=[]
    hashes={f:digest(f) for f in ['configs/split.json','configs/mac.lock','data/base.parquet','data/labels.parquet','data/graph.parquet']}
    for folder,name in FITS:
        t=time.monotonic()
        meta=json.loads((folder/(name+'.json')).read_text())
        model_path=folder/(name+'.joblib')
        if digest(model_path)!=meta['sha256'] or any(hashes[k]!=v for k,v in meta['inputs'].items() if k in hashes):
            raise ValueError("Invalid model or inputs")
        bundle=joblib.load(model_path)
        prep=bundle['prep']
        path=ROOT/(name+'.npz')
        result=ROOT/(name+'.json')
        if result.exists():
            history=json.loads(result.read_text())
            if (history.get('scores')!=digest(path) or history.get('model')!=meta['sha256']
                    or history.get('inputs')!=hashes or history.get('threshold')!=bundle['threshold']):
                raise ValueError("Prediction cache mismatch")
            raw=cached_predictions(path,ids)
        else:
            parts=[]
            for i in range(0,len(y),50000):
                sl=slice(i,i+50000)
                nums=np.column_stack([np.log1p(data[k][sl].astype(float)) for k in prep['numeric']])
                cats=prep['encoder'].transform(np.column_stack([data[k][sl] for k in ['pc','rc','fmt']]))
                X=np.column_stack((nums,cats)).astype(np.float32)
                parts.append(predict(bundle['method'],bundle['model'],X,prep))
            raw=np.concatenate(parts)
            p=bundle['calibration'].predict_proba(raw[:,None])[:,1]
            np.savez(path,raw=raw,p=p,ids=ids)
            history=dict(model=meta['sha256'],scores=digest(path),threshold=bundle['threshold'],inputs=hashes,
                         scoring_seconds=time.monotonic()-t,cohorts={})
            for label,mask in cohorts.items():
                history['cohorts'][label]=report(y[mask],raw[mask],p[mask],days[mask],ids[mask],bundle['threshold'])
            precision,recall,_=precision_recall_curve(y,raw)
            ix=np.unique(np.linspace(0,len(recall)-1,min(500,len(recall)),dtype=int))
            history['pr']=np.stack([recall[ix],precision[ix]],axis=1).tolist()
            history['sensitivity']={str(delta):operating(y,p>=bundle['threshold']*delta) for delta in [.5,1,2]}
            history['peak_rss']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            tmp=result.with_suffix('.tmp')
            tmp.write_text(json.dumps(history))
            tmp.replace(result)
        print(name,'verified',flush=True)
        if name.startswith(('tabular-17','graph-17')):
            rankings.append(raw)
    out=ROOT/'paired.json'
    if not out.exists():
        masks=[alerts(r,days,ids,50) for r in rankings]
        out.write_text(json.dumps(moving(y,minutes,*rankings,*masks),indent=2))

if __name__=='__main__':
    with threadpool_limits(limits=1,user_api='blas'):
        forward()
