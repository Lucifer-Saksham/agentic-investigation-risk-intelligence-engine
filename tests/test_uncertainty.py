import numpy as np
from sklearn.metrics import average_precision_score
from airie.uncertainty import Ranking,minute_weights,clustered,moving

def test_weighted_ap_ties():
    rng=np.random.default_rng(11)
    scores=rng.integers(0,12,100)
    minutes=rng.integers(0,25,len(scores))
    y=rng.integers(0,2,len(scores))
    ranking=Ranking(y,scores,minutes)
    for _ in range(20):
        w=minute_weights(25,rng,7)
        assert w.sum()==25
        np.testing.assert_allclose(ranking.ap(w),average_precision_score(y,scores,sample_weight=w[minutes]))

def test_identity():
    y=np.array([0,1,1])
    result=moving(y,np.array([0,1,2]),y,y,y,y,n=10)
    assert result['recall']['bounds']==result['ap']['bounds']==[0,0]
    assert clustered([0,0],['x','y'])['bounds']==[0,0]
