from fastapi.testclient import TestClient
from airie.workspace import app,queue,JOBS,details,scoped,analytical_evidence,OBJECTIVES,Input
import airie.workspace as workspace
from airie.agent import investigate
from airie.workspace import BodyLimitMiddleware
import pytest
import asyncio
import threading

@pytest.mark.local_assets
def test_local_routes():
    c=TestClient(app)
    assert c.get('/api/queue').status_code==403
    assert c.get('/api/queue',headers={'sec-fetch-site':'cross-site','x-airie':'studio'}).status_code==403
    assert c.get('/api/queue',headers={'sec-fetch-site':'same-origin','x-airie':'studio','origin':'https://attacker.example'}).status_code==403
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    rows=c.get('/api/queue',headers=h).json()
    assert len(rows)==250
    assert c.get('/api/case/'+str(rows[0]['id']),headers=h).status_code==200
    assert c.get('/api/case/1',headers=h).status_code==404
    assert c.get('/api/search?q='+('x'*161),headers=h).status_code==422

def test_missing_queue_asset_returns_safe_unavailable_response(monkeypatch):
    def missing(*args,**kwargs):
        raise FileNotFoundError('/private/local/path')
    monkeypatch.setattr(workspace,'verified_file',missing)
    workspace.queue.cache_clear()
    try:
        c=TestClient(app)
        response=c.get('/api/queue',headers={'x-airie':'studio','sec-fetch-site':'same-origin'})
        assert response.status_code==503
        assert response.json()['detail']=='Configured local research assets are unavailable or failed integrity validation'
        assert '/private/local/path' not in response.text
    finally:
        workspace.queue.cache_clear()

def test_run_validation(monkeypatch):
    edge=dict(id=777,time='2022-09-09 12:00',src='a:x',dst='b:y',amount='1.00',format='wire',risk=.5)
    monkeypatch.setattr(workspace,'queue',lambda:{777:edge})
    c=TestClient(app)
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    i=777
    assert c.post('/api/run/1',json={'objective':'amount'},headers=h).status_code==404
    assert c.post('/api/run/'+str(i),json={'objective':'shell'},headers=h).status_code==422
    assert c.post('/api/run/'+str(i),json={'objective':'amount','extra':'bad'},headers=h).status_code==422
    assert c.post('/api/run/'+str(i),json={'objective':'amount','mode':'shell'},headers=h).status_code==422
    assert c.post('/api/cancel/'+('a'*33),content=b'x'*5000,headers=h).status_code==413

def test_deterministic_is_default_and_modes_are_closed_vocabulary():
    assert Input(objective='amount').mode=='deterministic'
    assert Input(objective='amount',mode='ai_assisted').mode=='ai_assisted'
    with pytest.raises(Exception):
        Input(objective='amount',mode='shell')

def test_queue_and_case_responses_follow_typed_contracts(monkeypatch):
    edge=dict(id=777,time='2022-09-09 12:00',src='a:x',dst='b:y',amount='1.00',format='wire',risk=.5)
    monkeypatch.setattr(workspace,'queue',lambda:{777:edge})
    monkeypatch.setattr(workspace,'details',lambda i:dict(anchor=edge,history=[],score={
        'id':'risk/test','probability':.5,'margin':0.0,'time':edge['time'],'contributions':{},'retrospective':False}))
    c=TestClient(app);h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    queue_response=c.get('/api/queue',headers=h)
    case_response=c.get('/api/case/777',headers=h)
    assert queue_response.status_code==200
    assert set(queue_response.json()[0])==set(edge)
    assert case_response.status_code==200
    assert case_response.json()['anchor']['id']==777
    assert case_response.json()['score']['id']=='risk/test'

def test_malformed_saved_report_returns_safe_unavailable(monkeypatch,tmp_path):
    monkeypatch.setattr(workspace,'REPORTS',tmp_path)
    (tmp_path/('f'*32+'.json')).write_text('{malformed')
    c=TestClient(app)
    response=c.get('/api/reports',headers={'x-airie':'studio','sec-fetch-site':'same-origin'})
    assert response.status_code==503
    assert response.json()['detail']=='A saved investigation report is malformed or unavailable'
    assert str(tmp_path) not in response.text

def test_legacy_saved_report_is_preserved_but_not_promoted_to_verified(monkeypatch,tmp_path):
    import json
    monkeypatch.setattr(workspace,'REPORTS',tmp_path)
    job='a'*32
    legacy=dict(job=job,edge=777,objective='Historical objective',created=1.0,reviewed=False,
        result=dict(response=dict(disposition='answer',slots={'amount':dict(value='123',citations=['TX-777'])},reason=''),
                    trace=[],verified=True,seconds=.1,tokens=0),
        policy={'id':'policy-v1','text':'Fictional rule'},prediction=.1,model='historical/model',
        evidence=[{'id':777}],scope='Historical scope',
        coverage={'required':['amount'],'supported':['amount'],'missing':[]})
    path=tmp_path/(job+'.json');path.write_text(json.dumps(legacy))
    c=TestClient(app);h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    response=c.get('/api/reports',headers=h)
    assert response.status_code==200,response.text
    report=response.json()[0]
    assert report['mode']=='legacy_unknown'
    assert report['provider_mode']=='local'
    assert report['legacy_verification'] is True
    assert report['investigation_status']=='unverified'
    assert report['verification_status']=='withheld'
    assert report['coverage']['required']==['amount']
    assert report['result']['verified'] is False
    assert report['result']['response']['slots']['amount']['value']=='123'
    reviewed=c.post('/api/review/'+job,headers=h)
    assert reviewed.status_code==200,reviewed.text
    assert reviewed.json()['reviewed'] is True
    persisted=json.loads(path.read_text())
    assert persisted['investigation_status']=='unverified'

def test_cancel_completed_job_is_not_reported_as_requested():
    c=TestClient(app)
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    job='a'*32
    JOBS[job]=(dict(done=True,status='Succeeded'),threading.Event())
    try:
        response=c.post('/api/cancel/'+job,headers=h)
        assert response.status_code==200
        assert response.json()=={'requested':False,'status':'Succeeded'}
    finally:
        JOBS.pop(job,None)

def test_cancel_running_job_reports_request_truthfully():
    c=TestClient(app)
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    job='c'*32
    stop=threading.Event()
    JOBS[job]=(dict(done=False,status='Gathering evidence'),stop)
    try:
        response=c.post('/api/cancel/'+job,headers=h)
        assert response.json()=={'requested':True,'status':'cancellation_requested'}
        assert stop.is_set()
    finally:
        JOBS.pop(job,None)

def test_second_investigation_is_rejected_while_runtime_slot_is_held(monkeypatch):
    edge=dict(id=777,time='2022-09-09 12:00',src='a:x',dst='b:y',amount='1.00',format='wire',risk=.5)
    monkeypatch.setattr(workspace,'queue',lambda:{777:edge})
    c=TestClient(app)
    h={'x-airie':'studio','sec-fetch-site':'same-origin'}
    assert workspace.RUN.acquire(blocking=False)
    try:
        response=c.post('/api/run/777',json={'objective':'amount'},headers=h)
        assert response.status_code==409
    finally:
        workspace.RUN.release()

@pytest.mark.local_assets
def test_all_supported_objectives_verify_on_the_real_local_case():
    edge=next(iter(queue()))
    data=details(edge)
    for objective in OBJECTIVES:
        case_data=scoped(data,objective)
        case_data['derived_evidence'],case_data['derived_facts']=analytical_evidence(edge,objective)
        result=investigate(case_data,'S0')
        assert result['verified'],(objective,result['response'])

def test_chunked_body_limit_checks_streamed_bytes():
    async def check():
        calls=[]
        async def inner(scope,receive,send):
            calls.append(True)
        messages=iter([
            {'type':'http.request','body':b'a'*3000,'more_body':True},
            {'type':'http.request','body':b'b'*1500,'more_body':False},
        ])
        async def receive():
            return next(messages)
        sent=[]
        async def send(message):
            sent.append(message)
        scope={'type':'http','method':'POST','path':'/api/run/1','headers':[]}
        await BodyLimitMiddleware(inner,4096)(scope,receive,send)
        assert not calls
        assert sent[0]['status']==413
        assert b'Request too large' in sent[1]['body']
    asyncio.run(check())

def test_worker_persists_execution_and_investigation_status(monkeypatch,tmp_path):
    class RuntimeStub:
        def __init__(self,*args): pass
        def __enter__(self): raise AssertionError('deterministic mode must not start Qwen')
        def __exit__(self,*args): pass
    row=dict(id=7,time='2022-09-09 12:00',src='bank:a',dst='bank:b',amount='2.00',format='wire',risk=.7)
    monkeypatch.setattr(workspace,'Runtime',RuntimeStub)
    monkeypatch.setattr(workspace,'details',lambda i:dict(anchor=row,history=[],score={'probability':.7,'id':'p/7'}))
    monkeypatch.setattr(workspace,'analytical_evidence',lambda i,o:([],{}))
    monkeypatch.setattr(workspace,'encoder',lambda:object())
    systems=[]
    def deterministic(case,system,*args,**kwargs):
        systems.append(system)
        return dict(verified=False,response={'disposition':'missing','slots':{}},trace=[],seconds=.1)
    monkeypatch.setattr(workspace,'investigate',deterministic)
    monkeypatch.setattr(workspace,'REPORTS',tmp_path)
    job='b'*32
    state=dict(done=False,status='Starting',steps=[])
    JOBS[job]=(state,threading.Event())
    assert workspace.RUN.acquire(blocking=False)
    try:
        workspace.worker(job,7,'amount')
        assert state['status']=='Succeeded' and state['outcome']=='unsupported'
        assert systems==['S0'] and state['report']['mode']=='deterministic'
        assert state['report']['provider_mode']=='local'
        report=state['report']
        assert report['execution_status']=='succeeded'
        assert report['investigation_status']=='unsupported'
        assert report['verification_status']=='withheld'
        assert (tmp_path/(job+'.json')).is_file()
    finally:
        JOBS.pop(job,None)

def test_ai_assisted_worker_failure_is_terminal_and_releases_slot(monkeypatch,tmp_path):
    class RuntimeStub:
        def __init__(self,*args): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
    row=dict(id=7,time='2022-09-09 12:00',src='bank:a',dst='bank:b',amount='2.00',format='wire',risk=.7)
    monkeypatch.setattr(workspace,'Runtime',RuntimeStub)
    monkeypatch.setattr(workspace,'details',lambda i:dict(anchor=row,history=[],score={'probability':.7,'id':'p/7'}))
    monkeypatch.setattr(workspace,'analytical_evidence',lambda i,o:([],{}))
    monkeypatch.setattr(workspace,'encoder',lambda:object())
    def fail(*args,**kwargs):
        raise OSError('private path detail')
    monkeypatch.setattr(workspace,'investigate',fail)
    job='d'*32
    state=dict(done=False,status='Starting',steps=[])
    JOBS[job]=(state,threading.Event())
    assert workspace.RUN.acquire(blocking=False)
    try:
        workspace.worker(job,7,'amount',mode='ai_assisted')
        assert state['status']=='Failed' and state['execution_status']=='failed',state
        assert state['error']=='OSError' and state['done'],state
        assert 'private path detail' not in str(state)
        assert not workspace.RUN.locked()
    finally:
        JOBS.pop(job,None)

def test_worker_honors_cancellation_before_runtime_start():
    job='e'*32
    state=dict(done=False,status='Starting',steps=[])
    stop=threading.Event(); stop.set()
    JOBS[job]=(state,stop)
    assert workspace.RUN.acquire(blocking=False)
    try:
        workspace.worker(job,7,'amount')
        assert state['status']=='Cancelled' and state['execution_status']=='cancelled'
        assert state['done'] and not workspace.RUN.locked()
    finally:
        JOBS.pop(job,None)
