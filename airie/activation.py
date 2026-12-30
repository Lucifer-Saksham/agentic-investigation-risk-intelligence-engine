"""Validate a trained LightGBM checkpoint and its aligned forward-score file."""
import hashlib
import json
import re
from pathlib import Path

import duckdb
import joblib
import numpy as np

from airie.artifacts import contained,sha256

REQUIRED_INPUTS=('configs/split.json','configs/mac.lock','data/base.parquet','data/labels.parquet','data/graph.parquet')
SELECTION_KEYS={'method','leaves','child'}

def input_hashes(root):
    return {name:sha256(Path(root)/name) for name in REQUIRED_INPUTS}

def feature_schema(root):
    schema={}
    for name in ('base','graph'):
        path=Path(root)/'data'/f'{name}.parquet'
        with duckdb.connect() as db:
            result=db.execute('select * from read_parquet(?) limit 0',[str(path)])
            schema[name]=[column[0] for column in result.description]
    return schema

def schema_digest(schema):
    packed=json.dumps(schema,sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(packed).hexdigest()

def _selection(value):
    if (not isinstance(value,dict) or set(value)!=SELECTION_KEYS
            or value.get('method') not in ('tabular','graph')
            or type(value.get('leaves')) is not int or value['leaves']<2
            or type(value.get('child')) is not int or value['child']<1):
        raise ValueError('Unsupported or malformed LightGBM selection')
    return value

def validate_checkpoint(root,fit_directory,checkpoint):
    """Validate and load a compatible trusted checkpoint and its training inputs."""
    root=Path(root).resolve()
    fits=contained(root,'artifacts/fits')
    fit=contained(root,fit_directory)
    if not fit.is_relative_to(fits) or not fit.is_dir():
        raise ValueError('Fit directory must be under artifacts/fits')
    selected=json.loads((fit/'selected.json').read_text())
    selected=_selection(selected)
    checkpoint_path=contained(fit,checkpoint)
    if checkpoint_path.parent!=fit or checkpoint_path.suffix!='.joblib':
        raise ValueError('Checkpoint must be a direct file in the selected fit directory')
    checkpoint_sha=sha256(checkpoint_path)
    model_meta=json.loads(checkpoint_path.with_suffix('.json').read_text())
    if (model_meta.get('sha256')!=checkpoint_sha or model_meta.get('id')!=checkpoint_path.stem
            or type(model_meta.get('seed')) is not int
            or model_meta.get('graph') is not (selected['method']=='graph')):
        raise ValueError('Checkpoint metadata does not match the selected model')
    match=re.fullmatch(r'(tabular|graph)-(\d+)-(\d+)-(\d+)',checkpoint_path.stem)
    if not match or int(match.group(2))!=model_meta['seed'] or (match.group(1),int(match.group(3)),int(match.group(4)))!=(
            selected['method'],selected['leaves'],selected['child']):
        raise ValueError('Checkpoint identity does not match selected model parameters')

    inputs=input_hashes(root)
    if not isinstance(model_meta.get('inputs'),dict) or any(
            model_meta['inputs'].get(name)!=digest for name,digest in inputs.items()):
        raise ValueError('Checkpoint dataset or feature provenance is stale')
    schema=feature_schema(root)
    available=set(schema['base'])|set(schema['graph'])
    bundle=joblib.load(checkpoint_path)
    if not isinstance(bundle,dict) or bundle.get('method')!=selected['method']:
        raise ValueError('Checkpoint is not a compatible LightGBM bundle')
    prep=bundle.get('prep')
    if not isinstance(prep,dict):
        raise ValueError('Checkpoint feature preparation is malformed')
    numeric,names,encoder=prep.get('numeric'),prep.get('names'),prep.get('encoder')
    if (not isinstance(numeric,list) or not numeric or not all(isinstance(x,str) for x in numeric)
            or not set(numeric).issubset(available) or not isinstance(names,list)
            or not all(isinstance(x,str) for x in names)
            or not callable(getattr(encoder,'transform',None))
            or not callable(getattr(encoder,'get_feature_names_out',None))):
        raise ValueError('Checkpoint feature schema is incompatible with current parquet data')
    encoded=list(encoder.get_feature_names_out(['pc','rc','fmt']))
    if names!=numeric+encoded:
        raise ValueError('Checkpoint feature order does not match its encoder')
    graph_features={'pair_count','out_degree','in_degree','reciprocal','concentration'}
    if (selected['method']=='graph' and not graph_features.issubset(numeric)
            or selected['method']=='tabular' and graph_features.intersection(numeric)):
        raise ValueError('Checkpoint does not match its declared graph feature family')
    model=bundle.get('model')
    if (not callable(getattr(model,'predict',None))
            or not callable(getattr(model,'num_feature',None))
            or model.num_feature()!=len(names)
            or not callable(getattr(bundle.get('calibration'),'predict_proba',None))
            or type(bundle.get('threshold')) not in (float,int)
            or not np.isfinite(bundle['threshold']) or not 0<=bundle['threshold']<=1):
        raise ValueError('Checkpoint model or calibration dimensions are incompatible')

    return dict(root=root,fit=fit,checkpoint=checkpoint_path,checkpoint_sha=checkpoint_sha,
                selection=selected,metadata=model_meta,bundle=bundle,inputs=inputs,schema=schema)

def score_batch(bundle,rows):
    """Score one bounded feature batch without labels or research metrics."""
    if not rows:return np.empty(0,dtype=np.int64),np.empty(0),np.empty(0)
    prep=bundle['prep']
    ids=np.asarray([row['id'] for row in rows])
    numeric=np.column_stack([np.log1p(np.asarray([row[name] for row in rows],dtype=float))
                             for name in prep['numeric']])
    categorical=np.asarray([[row[name] for name in ('pc','rc','fmt')] for row in rows],dtype=object)
    encoded=prep['encoder'].transform(categorical)
    if hasattr(encoded,'toarray'):encoded=encoded.toarray()
    features=np.column_stack((numeric,np.asarray(encoded,dtype=float))).astype(np.float32)
    raw=np.asarray(bundle['model'].predict(features,raw_score=True,num_threads=1),dtype=float)
    probability=np.asarray(bundle['calibration'].predict_proba(raw[:,None])[:,1],dtype=float)
    if (raw.shape!=(len(rows),) or probability.shape!=(len(rows),)
            or not np.isfinite(raw).all() or not np.isfinite(probability).all()
            or np.any((probability<0)|(probability>1))):
        raise ValueError('Model returned invalid calibrated scores')
    return ids,raw,probability

def validate_activation(root,fit_directory,checkpoint,prediction,expected_ids):
    """Return a ready-to-write risk_model config or reject the candidate pair."""
    candidate=validate_checkpoint(root,fit_directory,checkpoint)
    root=candidate['root'];fit=candidate['fit'];checkpoint_path=candidate['checkpoint']
    checkpoint_sha=candidate['checkpoint_sha'];selected=candidate['selection']
    model_meta=candidate['metadata'];bundle=candidate['bundle'];inputs=candidate['inputs']
    schema=candidate['schema']
    prediction_path=contained(root,prediction)
    if not prediction_path.is_file() or prediction_path.suffix!='.npz':
        raise FileNotFoundError('Prediction artifact is missing or has an unsupported format')
    prediction_sha=sha256(prediction_path)
    prediction_meta=json.loads(prediction_path.with_suffix('.json').read_text())
    if (prediction_meta.get('model')!=checkpoint_sha or prediction_meta.get('scores')!=prediction_sha
            or prediction_meta.get('inputs')!=inputs
            or prediction_meta.get('threshold')!=bundle.get('threshold')):
        raise ValueError('Prediction provenance does not match checkpoint and current data')
    expected=np.asarray(expected_ids)
    with np.load(prediction_path,allow_pickle=False) as saved:
        if set(saved.files)!={'raw','p','ids'}:
            raise ValueError('Unexpected prediction artifact fields')
        raw,p,ids=saved['raw'],saved['p'],saved['ids']
    if (expected.ndim!=1 or ids.ndim!=1 or raw.shape!=expected.shape or p.shape!=expected.shape
            or not np.array_equal(ids,expected) or len(np.unique(ids))!=len(ids)
            or not np.isfinite(raw).all() or not np.isfinite(p).all()
            or np.any((p<0)|(p>1))):
        raise ValueError('Prediction artifact is corrupted or misaligned')
    calibrated=bundle['calibration'].predict_proba(raw[:,None])[:,1]
    if not np.allclose(calibrated,p,rtol=1e-7,atol=1e-12):
        raise ValueError('Prediction probabilities do not match checkpoint calibration')
    return dict(
        fit_directory=str(fit.relative_to(root)),selection=selected,
        checkpoint=checkpoint_path.name,sha256=checkpoint_sha,
        prediction_path=str(prediction_path.relative_to(root)),
        prediction_sha256=prediction_sha,prediction_rows=int(len(expected)),
        provenance=dict(model_id=model_meta['id'],training_seed=model_meta['seed'],
            feature_schema_sha256=schema_digest(schema),training_inputs=inputs,
            prediction_inputs=prediction_meta['inputs'],calibration='embedded-in-checkpoint'))
