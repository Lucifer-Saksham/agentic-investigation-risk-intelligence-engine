"""Local read-only case workspace. Only the private review directory is writable."""
from pathlib import Path
from functools import lru_cache
import json,threading,time,uuid
from typing import Literal
from datetime import datetime
import numpy as np
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,ConfigDict
from airie.risk import Risk
from airie.train import digest
from airie.data import SPLIT

ROOT=Path('artifacts')
FORWARD=ROOT/'forward-v1'
LOCK=threading.RLock()
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware('http')
async def guard(request:Request,call_next):
    if request.headers.get('host') not in ('127.0.0.1:8765','localhost:8765','testserver','127.0.0.1:8000'):
        return JSONResponse({'detail':'Host rejected'},400)
    if request.url.path.startswith('/api/') and (request.headers.get('x-airie')!='studio' or request.headers.get('sec-fetch-site')!='same-origin'):
        return JSONResponse({'detail':'Local client only'},403)
    if request.url.path.startswith('/api/') and request.method=='POST' and (not request.headers.get('content-length','0').isdigit() or int(request.headers.get('content-length','0'))>4096):
        return JSONResponse({'detail':'Request too large'},413)
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
       'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"})
    return response

@lru_cache
def risk():
    return Risk(next((ROOT/'fits').glob('25e05cbe*/selected.json')).parent)

@lru_cache
def queue():
    with LOCK:
        path=FORWARD/'graph-17-31-200.npz'
        if digest(path)!=json.loads(path.with_suffix('.json').read_text())['scores']:
            raise ValueError('Queue digest mismatch')
        with np.load(path) as scores:
            ids=scores['ids']
            p=scores['p']
        rows=risk().db.execute("""select id,ts,src,dst,paid,fmt from edges where
            pc='US Dollar' and rc=pc and src<>dst and ts>=timestamp '2022-09-09'
            and ts<timestamp '2022-09-10' and paid=round(paid,2)""").fetchall()
        prob=dict(zip(ids.tolist(),p.tolist()))
        rows.sort(key=lambda r:(-prob[r[0]],r[0]))
        return {i:dict(id=i,time=str(t)[:16],src=s,dst=d,amount=str(v.quantize(1) if v==int(v) else round(v,2)),
                      format=f,risk=prob[i]) for i,t,s,d,v,f in rows[:250]}

@app.get('/api/queue')
def alerts():
    return list(queue().values())

@lru_cache(maxsize=64)
def details(i):
    if i not in queue():
        raise HTTPException(404,'Outside the review queue')
    row=queue()[i]
    with LOCK:
        model=risk()
        history=model.db.execute("""select id,ts,src,dst,paid,fmt from edges where ts<?::timestamp
            and pc='US Dollar' and rc=pc and paid=round(paid,2)
            and (src in (?,?) or dst in (?,?)) order by ts desc,id limit 20""",
            [row['time'],row['src'],row['dst'],row['src'],row['dst']]).fetchall()
        score=model.get(i,datetime.fromisoformat(row['time']))
    if abs(score['probability']-row['risk'])>1e-6:
        raise ValueError('Score mismatch')
    return dict(anchor=row,history=[dict(id=j,time=str(t)[:16],src=s,dst=d,amount=str(round(v,2)),format=f)
        for j,t,s,d,v,f in history],score=score)

@app.get('/api/case/{i}')
def case(i:int):
    return details(i)

from decimal import Decimal
from airie.agent import investigate
from airie.inference import Runtime
from airie.retrieval import Encoder
from airie.policies import policies

REPORTS=ROOT/'reports'
JOBS={}
RUN=threading.Lock()
OBJECTIVES={
 'amount':'What amount in USD cents did the sender pay on the anchor?',
 'count':'Find the historical count of outgoing transfers for the sender.',
 'incoming':'Find the historical total of incoming transfers for the sender in USD cents.',
 'outgoing':'Find the historical total of outgoing transfers for the sender in USD cents.',
 'mutual':'Identify whether the anchor accounts previously paid each other (yes/no).',
 'threshold':'Find the historical total of outgoing transfers for the sender in USD cents. Does it strictly exceed the USD review threshold in cents under a1f1e0000001? Include threshold and yes/no.',
}
POLICY=dict(id='review-usd-v1',text='Fictional research policy a1f1e0000001 v1. USD review threshold in cents = 1000000.')
class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    objective:Literal['amount','count','incoming','outgoing','mutual','threshold']

def scoped(d,objective):
    def transfer(r):
        minute=int((datetime.fromisoformat(r['time'])-datetime(2022,1,1)).total_seconds()//60)
        return dict(id='TX-'+str(r['id']),sender=r['src'],receiver=r['dst'],minute=minute,
            cents=int(Decimal(r['amount'])*100),currency='USD')
    return dict(id=str(d['anchor']['id']),anchor=transfer(d['anchor']),records=list(map(transfer,d['history'])),
         objective=OBJECTIVES[objective],policies=[POLICY],untrusted_note='')

@lru_cache
def encoder():
    return Encoder()

def save(report):
    REPORTS.mkdir(exist_ok=True)
    path=REPORTS/(report['job']+'.json')
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(report))
    tmp.replace(path)

def worker(job,i,objective):
    state,stop=JOBS[job]
    try:
        state['status']='Loading Qwen 7B'
        data=details(i)
        case=scoped(data,objective)
        def observe(event):
            if event['kind']=='tool':
                state['steps'].append(event['tool'])
            if event['kind']=='repair':
                state['steps'].append('Plan repair')
        with Runtime(2) as rt:
            state['status']='Gathering evidence'
            result=investigate(case,'S4',rt,encoder(),stop.is_set,on_step=observe)
        if stop.is_set():
            raise InterruptedError()
        print('WORKER_COMPLETE',flush=True)
        report=dict(job=job,edge=i,objective=case['objective'],created=time.time(),reviewed=False,
            result=result,policy=POLICY,prediction=data['score']['probability'],model=data['score']['id'],
            evidence=[data['anchor'],*data['history']],scope='Most recent 20 eligible prior USD transfers touching the anchor accounts. Amounts in cents.')
        save(report)
        state.update(status='Complete',report=report)
    except InterruptedError:
        state['status']='Cancelled'
    except Exception as exc:
        state.update(status='Failed',error=type(exc).__name__)
    finally:
        state['done']=True
        RUN.release()

@app.post('/api/run/{i}')
def start(i:int,request:Input):
    if i not in queue():
        raise HTTPException(404)
    if not RUN.acquire(blocking=False):
        raise HTTPException(409,'One investigation already active')
    job=uuid.uuid4().hex
    while len(JOBS)>=30:
        JOBS.pop(next(iter(JOBS)))
    JOBS[job]=dict(job=job,status='Starting',steps=[],done=False),threading.Event()
    threading.Thread(target=worker,args=(job,i,request.objective),daemon=True).start()
    return {'job':job}

@app.get('/api/job/{job}')
def status(job:str):
    if job not in JOBS:
        raise HTTPException(404)
    return JOBS[job][0]

@app.post('/api/cancel/{job}')
def cancel(job:str):
    if job not in JOBS:
        raise HTTPException(404)
    JOBS[job][1].set()
    return {'requested':True}

@app.get('/api/reports')
def reports():
    return [json.loads(p.read_text()) for p in sorted(REPORTS.glob('*.json'),key=lambda p:-p.stat().st_mtime)[:100]]

@app.post('/api/review/{job}')
def review(job:str):
    import re
    if not re.fullmatch('[0-9a-f]{32}',job):
        raise HTTPException(404)
    path=REPORTS/(job+'.json')
    if not path.exists():
        raise HTTPException(404)
    with LOCK:
        report=json.loads(path.read_text())
        report.update(reviewed=True,reviewTime=time.time())
        save(report)
    return report

@app.get('/api/search')
def search(q:str=''):
    if len(q)>160:
        raise HTTPException(422)
    index=policies(encoder())
    try:
        ranks=index.rank(q) if q.strip() else {}
        return dict(docs=index.docs,ranks=ranks,threshold=POLICY)
    finally:
        index.db.close()

@app.get('/api/research')
def research():
    results=json.loads((ROOT/'final-v1/results.json').read_text())
    scores={p.stem:json.loads(p.read_text()) for p in FORWARD.glob('*-17-*.json')}
    cases=[]
    for p in sorted((ROOT/'final-v1/sealed-S4-0').glob('*.json')):
        r=json.loads(p.read_text())
        cases.append(dict(id=r['id'],seconds=r['seconds'],disposition=r.get('response',{}).get('disposition','failed')))
    return dict(scores=scores,paired=json.loads((FORWARD/'paired.json').read_text()),systems=results,cases=cases)

@app.get('/api/benchmark/{case_id}')
def benchmark(case_id:str):
    import re
    if not re.fullmatch('[0-9a-f]{12}',case_id):
        raise HTTPException(404)
    path=ROOT/'final-v1/sealed-S4-0'/(case_id+'.json')
    if not path.exists():
        raise HTTPException(404)
    question=next(c for c in map(json.loads,(ROOT/'benchmark/inputs/sealed.jsonl').read_text().splitlines()) if c['id']==case_id)
    return dict(question=question,record=json.loads(path.read_text()))

@app.get('/api/system')
def system():
    return dict(split=SPLIT,assets=json.loads(Path('configs/assets.json').read_text()),
        busy=RUN.locked(),runtime=(ROOT/'runtime/bin/llama-server').is_file())
