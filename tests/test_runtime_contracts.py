"""Regression checks for artifact lifecycle, evidence identity and safe failures."""
import json
import threading
from fastapi.testclient import TestClient
import airie.workspace as ws


def test_host_and_header_bounds():
    client=TestClient(ws.app)
    headers={'x-airie':'studio','sec-fetch-site':'same-origin'}
    assert client.get('/api/system',headers=dict(headers,host='external.example')).status_code==400
    assert client.post('/api/run/1',headers={**headers,'content-length':'9'*5000}).status_code==413


def test_receipt_rechecked_before_persistence(monkeypatch,tmp_path):
    row=dict(id=7,time='2022-09-09 12:00',src='bank:a',dst='bank:b',amount='2.00',format='wire',risk=.7)
    monkeypatch.setattr(ws,'details',lambda i:dict(anchor=row,history=[],score={'probability':.7,'id':'p/7'}))
    responses=iter([([],{}),([{'changed':True}],{})])
    monkeypatch.setattr(ws,'analytical_evidence',lambda i,o:next(responses))
    monkeypatch.setattr(ws,'REPORTS',tmp_path)
    job='d'*32
    state={}
    monkeypatch.setitem(ws.JOBS,job,(state,threading.Event()))
    assert ws.RUN.acquire(blocking=False)
    ws.worker(job,7,'outgoing')
    assert state['execution_status']=='failed' and not list(tmp_path.iterdir())


def test_research_ignores_queue_only_sidecars(monkeypatch,tmp_path):
    monkeypatch.setattr(ws,'FORWARD',tmp_path)
    monkeypatch.setattr(ws,'ROOT',tmp_path)
    (tmp_path/'final-v1').mkdir()
    for name in ('final-v1/results','paired','graph-17-31-200-extra'):
        (tmp_path/(name+'.json')).write_text('{}')
    model={'cohorts':{'all':{}}}
    (tmp_path/'graph-17-31-200.json').write_text(json.dumps(model))
    assert ws.research()['scores']=={'graph-17-31-200':model}
