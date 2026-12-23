"""Development-only fits. Persist each completed model and calibration separately."""
import hashlib,json,platform,resource,subprocess,time,warnings
from pathlib import Path
import duckdb,joblib,lightgbm as lgb,numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.metrics import average_precision_score,brier_score_loss
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits
from airie.data import SPLIT

def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def load(graph=False):
    con=duckdb.connect()
    con.execute("set threads=3")
    con.execute("set memory_limit='2GB'")
    extra="join 'data/graph.parquet' using(id)" if graph else ""
    d=con.execute(f"""select * exclude(ts,id) from 'data/base.parquet'
    join 'data/labels.parquet' using(id) {extra}
    where ts<=?::timestamp order by ts,id""",[SPLIT['blocks']['calibration']['end']]).fetchnumpy()
    y=d.pop('label')
    cuts=np.cumsum([SPLIT['blocks'][k]['rows'] for k in ['train','selection','calibration']])
    for i,k in enumerate(['train','selection','calibration']):
        if y[0 if not i else cuts[i-1]:cuts[i]].sum()!=SPLIT['blocks'][k]['positive']:
            raise ValueError('Label count mismatch')
    cat=['pc','rc','fmt']
    items=np.column_stack([d.pop(k) for k in cat])
    encoder=OneHotEncoder(handle_unknown='ignore',sparse_output=False,dtype=np.float32).fit(items[:cuts[0]])
    names=list(d)+list(encoder.get_feature_names_out(cat))
    X=np.empty((len(y),len(names)),dtype=np.float32)
    for i,v in enumerate(d.values()):
        X[:,i]=np.log1p(v.astype(np.float64))
    for start in range(0,len(y),100000):
        X[start:start+100000,len(d):]=encoder.transform(items[start:start+100000])
    if not np.isfinite(X).all():
        raise ValueError('Nonfinite input')
    return X,y,cuts,dict(encoder=encoder,names=names,numeric=list(d))

def predict(method,model,X,prep):
    if method=='rule':
        return X[:,prep['names'].index('src_frequency')].astype(float)
    if method=='lr':
        scaler,lr=model
        return lr.decision_function(scaler.transform(X))
    if method=='iso':
        return -model.score_samples(X)
    return model.predict(X,raw_score=True,num_threads=4)

def run(graph=False):
    inputs=['configs/mac.lock','configs/split.json','configs/protocol.sha256','data/base.parquet','data/labels.parquet',
            'airie/data.py','airie/features.py',__file__]
    if graph:
        inputs+=['data/graph.parquet','airie/graph.py']
    revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    context=dict(inputs={str(k):digest(k) for k in inputs},hardware=platform.machine(),graph=graph)
    root=Path('artifacts/fits')/hashlib.sha256(json.dumps(context,sort_keys=True).encode()).hexdigest()
    root.mkdir(parents=True,exist_ok=True)
    print(root,flush=True)
    X,y,(n,m,end),prep=load(graph)
    print(X.shape,flush=True)
    def fit(method,seed=17,leaves=0,child=0):
        key=f'{method}-{seed}-{leaves}-{child}'
        meta=root/(key+'.json')
        path=root/(key+'.joblib')
        if meta.exists():
            info=json.loads(meta.read_text())
            if info['sha256']!=digest(path):
                raise ValueError('Corrupt checkpoint')
            return info['ap']
        start=time.monotonic()
        history={}
        print('starting',key,flush=True)
        if method=='rule':
            model=None
        elif method=='lr':
            scaler=StandardScaler().fit(X[:n])
            with warnings.catch_warnings():
                warnings.simplefilter('error',ConvergenceWarning)
                lr=LogisticRegression(max_iter=2000,tol=1e-7,random_state=seed).fit(scaler.transform(X[:n]),y[:n])
            model=(scaler,lr)
        elif method=='iso':
            model=IsolationForest(random_state=seed,n_jobs=3,max_samples=256).fit(X[:n])
        else:
            tr=lgb.Dataset(X[:n],label=y[:n],feature_name=prep['names'])
            va=lgb.Dataset(X[n:m],label=y[n:m],reference=tr)
            params=dict(objective='binary',metric='average_precision',learning_rate=.05,num_leaves=leaves,
                        min_data_in_leaf=child,feature_fraction=.9,seed=seed,num_threads=5,
                        verbosity=-1,deterministic=True,force_col_wise=True)
            model=lgb.train(params,tr,num_boost_round=10000,valid_sets=[va],callbacks=[
                lgb.early_stopping(100),lgb.record_evaluation(history),lgb.log_evaluation(50)])
            if model.best_iteration>9900:
                raise RuntimeError('Unfinished at resource boundary')
        scores=predict(method,model,X[n:],prep)
        ap=float(average_precision_score(y[n:m],scores[:m-n]))
        raw=scores[m-n:].reshape(-1,1)
        calibration=LogisticRegression(C=1e6,max_iter=1000,tol=1e-10).fit(raw,y[m:])
        p=calibration.predict_proba(raw)[:,1]
        joblib.dump(dict(model=model,method=method,prep=prep,calibration=calibration,
                         threshold=float(np.quantile(p,.995))),path)
        info=dict(context,git=revision,id=key,ap=ap,history=history,seed=seed,sha256=digest(path),
                  calibration_brier=float(brier_score_loss(y[m:],p)),slope=float(calibration.coef_[0,0]),
                  seconds=time.monotonic()-start,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  status='complete')
        meta.write_text(json.dumps(info,indent=2))
        print(key,ap,info['slope'],info['seconds'],flush=True)
        return ap
    if not graph:
        fit('rule')
        fit('lr')
        fit('iso')
    method='graph' if graph else 'tabular'
    _,neg,child=max((fit(method,17,l,c),-l,c) for l in [15,31] for c in [50,200])
    for seed in [41,73]:
        fit(method,seed,-neg,child)
        if not graph:
            fit('iso',seed)
    (root/'selected.json').write_text(json.dumps(dict(method=method,leaves=-neg,child=child)))

if __name__=='__main__':
    import sys
    with threadpool_limits(limits=1,user_api='blas'):
        run('--graph' in sys.argv)
