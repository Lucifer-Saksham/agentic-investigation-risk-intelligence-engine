from pathlib import Path
import pytest
from airie.risk import Risk
from airie.artifacts import runtime_config
from airie.data import SPLIT

@pytest.mark.local_assets
@pytest.mark.skipif(not list(Path('artifacts/fits').glob('*/graph-17-31-200.joblib')),reason='local training required')
def test_score_provenance():
    risk=Risk.from_config(runtime_config())
    train=SPLIT['blocks']['train']['end']
    edge=risk.db.execute('select id from edges where ts>?::timestamp order by ts,id limit 1',[train]).fetchone()[0]
    result=risk.get(edge,SPLIT['blocks']['selection']['end'])
    assert result['retrospective'] and result['kind']=='prediction'
    assert sum(result['contributions'].values())==pytest.approx(result['margin'])
    with pytest.raises(LookupError):
        risk.get(edge,train)
    with pytest.raises(ValueError):
        risk.get(True,train)
