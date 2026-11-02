import numpy as np
import pytest
from experiments.predictive import cached_predictions

def test_prediction_cache_alignment_and_shape(tmp_path):
    ids=np.array([10,20,30])
    path=tmp_path/'scores.npz'
    np.savez(path,ids=ids,raw=np.array([-.1,0,.1]),p=np.array([.2,.4,.8]))
    assert np.array_equal(cached_predictions(path,ids),[-.1,0,.1])
    with pytest.raises(ValueError,match='population or alignment'):
        cached_predictions(path,np.array([20,10,30]))

def test_prediction_cache_rejects_nonfinite_and_unexpected_fields(tmp_path):
    ids=np.array([1,2])
    path=tmp_path/'scores.npz'
    np.savez(path,ids=ids,raw=np.array([0,np.nan]),p=np.array([.2,.3]))
    with pytest.raises(ValueError,match='population or alignment'):
        cached_predictions(path,ids)
    np.savez(path,ids=ids,raw=np.zeros(2),p=np.zeros(2),other=np.zeros(2))
    with pytest.raises(ValueError,match='fields'):
        cached_predictions(path,ids)
