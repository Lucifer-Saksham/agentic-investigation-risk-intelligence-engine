import json

import duckdb
import numpy as np
import pytest

from airie.activation import REQUIRED_INPUTS,score_batch,validate_activation
from airie.artifacts import sha256

class Encoder:
    def get_feature_names_out(self,features):
        assert features==['pc','rc','fmt']
        return []
    def transform(self,values):
        return np.empty((len(values),0))

class Booster:
    def __init__(self,count):self.count=count
    def predict(self,values,**kwargs):return np.sum(values,axis=1)*0
    def num_feature(self):return self.count

class Calibration:
    def predict_proba(self,values):
        p=1/(1+np.exp(-values[:,0]))
        return np.column_stack((1-p,p))

def fixture(root):
    fit=root/'artifacts/fits/fit-a'
    prediction=root/'artifacts/forward-v1/scores.npz'
    fit.mkdir(parents=True);prediction.parent.mkdir(parents=True)
    (root/'configs').mkdir(exist_ok=True);(root/'data').mkdir(exist_ok=True)
    (root/'configs/split.json').write_text('{}')
    (root/'configs/mac.lock').write_text('locked')
    (root/'data/labels.parquet').write_bytes(b'fixture labels')
    db=duckdb.connect()
    db.execute('create table base as select 1::bigint id, 1.25::double paid, 0::double received, 0::int hr, 1::int dow, 0::double src_frequency, 0::double src_volume, 0::double dst_frequency, 0::double dst_volume, \'USD\' pc, \'USD\' rc, \'Wire\' fmt')
    db.execute('copy base to ? (format parquet)',[str(root/'data/base.parquet')])
    db.execute('create table graph as select 1::bigint id, 0::int pair_count, 0::int out_degree, 0::int in_degree, 0::int reciprocal, 0::double concentration')
    db.execute('copy graph to ? (format parquet)',[str(root/'data/graph.parquet')])
    db.close()
    selected={'method':'graph','leaves':3,'child':2}
    (fit/'selected.json').write_text(json.dumps(selected))
    numeric=['paid','pair_count','out_degree','in_degree','reciprocal','concentration']
    bundle={'method':'graph','model':Booster(len(numeric)),'calibration':Calibration(),
            'threshold':.25,'prep':{'numeric':numeric,'names':numeric,'encoder':Encoder()}}
    import joblib
    checkpoint=fit/'graph-17-3-2.joblib'
    joblib.dump(bundle,checkpoint)
    model_sha=sha256(checkpoint)
    inputs={name:sha256(root/name) for name in REQUIRED_INPUTS}
    (fit/'graph-17-3-2.json').write_text(json.dumps({
        'sha256':model_sha,'id':'graph-17-3-2','seed':17,'graph':True,'inputs':inputs}))
    np.savez(prediction,ids=np.array([101,102]),raw=np.array([-.5,.5]),p=Calibration().predict_proba(np.array([[-.5],[.5]]))[:,1])
    (prediction.with_suffix('.json')).write_text(json.dumps({
        'model':model_sha,'scores':sha256(prediction),'inputs':inputs,'threshold':.25}))
    return 'artifacts/fits/fit-a',checkpoint.name,'artifacts/forward-v1/scores.npz'

def test_activation_accepts_explicit_compatible_model_and_aligned_scores(tmp_path):
    fit,checkpoint,prediction=fixture(tmp_path)
    config=validate_activation(tmp_path,fit,checkpoint,prediction,np.array([101,102]))
    assert config['selection']=={'method':'graph','leaves':3,'child':2}
    assert config['prediction_rows']==2
    assert config['provenance']['model_id']=='graph-17-3-2'
    assert config['provenance']['calibration']=='embedded-in-checkpoint'
    assert len(config['provenance']['feature_schema_sha256'])==64

def test_score_batch_uses_checkpoint_feature_order_and_calibration():
    numeric=['paid','pair_count','out_degree','in_degree','reciprocal','concentration']
    bundle={'method':'graph','model':Booster(len(numeric)),'calibration':Calibration(),
            'prep':{'numeric':numeric,'names':numeric,'encoder':Encoder()}}
    rows=[dict(id=201,paid=1.,pair_count=0,out_degree=1,in_degree=0,reciprocal=0,concentration=1.,
               pc='USD',rc='USD',fmt='Wire')]
    ids,raw,probability=score_batch(bundle,rows)
    np.testing.assert_array_equal(ids,[201])
    assert raw.shape==probability.shape==(1,)
    assert 0<=probability[0]<=1

def test_activation_rejects_missing_stale_and_misaligned_artifacts(tmp_path):
    fit,checkpoint,prediction=fixture(tmp_path)
    with pytest.raises(FileNotFoundError):
        validate_activation(tmp_path,fit,checkpoint,'artifacts/forward-v1/missing.npz',np.array([101,102]))
    with pytest.raises(ValueError,match='misaligned'):
        validate_activation(tmp_path,fit,checkpoint,prediction,np.array([102,101]))
    (tmp_path/'data/base.parquet').write_bytes(b'changed input')
    with pytest.raises(ValueError,match='provenance is stale'):
        validate_activation(tmp_path,fit,checkpoint,prediction,np.array([101,102]))

def test_activation_rejects_corrupted_checkpoint_and_unsafe_fit_path(tmp_path):
    fit,checkpoint,prediction=fixture(tmp_path)
    (tmp_path/fit/checkpoint).write_bytes(b'corrupted')
    with pytest.raises(ValueError,match='metadata'):
        validate_activation(tmp_path,fit,checkpoint,prediction,np.array([101,102]))
    with pytest.raises(ValueError,match='escapes configured root'):
        validate_activation(tmp_path,'../escape',checkpoint,prediction,np.array([101,102]))

def test_activation_rejects_checkpoint_family_mismatch(tmp_path):
    fit,checkpoint,prediction=fixture(tmp_path)
    selected=tmp_path/fit/'selected.json'
    selected.write_text(json.dumps({'method':'tabular','leaves':3,'child':2}))
    with pytest.raises(ValueError,match='Checkpoint metadata'):
        validate_activation(tmp_path,fit,checkpoint,prediction,np.array([101,102]))

def test_activation_rejects_valid_digest_with_inconsistent_calibration(tmp_path):
    fit,checkpoint,prediction=fixture(tmp_path)
    path=tmp_path/prediction
    np.savez(path,ids=np.array([101,102]),raw=np.array([-.5,.5]),p=np.array([.2,.8]))
    meta=path.with_suffix('.json')
    meta.write_text(json.dumps(dict(json.loads(meta.read_text()),scores=sha256(path))))
    with pytest.raises(ValueError,match='calibration'):
        validate_activation(tmp_path,fit,checkpoint,prediction,np.array([101,102]))
