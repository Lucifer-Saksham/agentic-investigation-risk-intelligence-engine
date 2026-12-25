from fastapi.testclient import TestClient
from airie.workspace import app,queue

def test_local_routes():
    c=TestClient(app)
    assert c.get('/api/queue').status_code==403
    assert c.get('/api/queue',headers={'sec-fetch-site':'cross-site','x-airie':'studio'}).status_code==403
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    rows=c.get('/api/queue',headers=h).json()
    assert len(rows)==250
    assert c.get('/api/case/'+str(rows[0]['id']),headers=h).status_code==200
    assert c.get('/api/case/1',headers=h).status_code==404
    assert c.get('/api/search?q='+('x'*161),headers=h).status_code==422

def test_run_validation():
    c=TestClient(app)
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    i=next(iter(queue()))
    assert c.post('/api/run/1',json={'objective':'amount'},headers=h).status_code==404
    assert c.post('/api/run/'+str(i),json={'objective':'shell'},headers=h).status_code==422
    assert c.post('/api/run/'+str(i),json={'objective':'amount','extra':'bad'},headers=h).status_code==422
