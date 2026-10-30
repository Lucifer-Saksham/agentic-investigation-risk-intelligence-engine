import numpy as np
import pytest
from airie.metrics import alerts,report

def test_ties_days_and_rounding():
    score=np.ones(202)
    days=np.r_[np.zeros(201),1]
    assert list(np.flatnonzero(alerts(score,days,np.arange(202)[::-1],50)))==[199,200,201]

def test_calibration():
    y=np.array([0,1])
    s=report(y,y,y,y,y,.5)
    assert s['ece']==0 and s['point']['f1']==1 and s['bins'][9]['observed']==1
    with pytest.raises(ValueError):
        report(y,y,np.array([np.nan,1]),y,y,.5)
