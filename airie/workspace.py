"""Local read-only case workspace. Only the private review directory is writable."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,threading,time,uuid
import zipfile
from typing import Any,Literal
from datetime import datetime
import numpy as np
import duckdb
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,ConfigDict
from airie.risk import Risk
from airie.data import SPLIT
from airie.artifacts import runtime_config,verified_file,sha256 as digest

ROOT=Path('artifacts')
FORWARD=ROOT/'forward-v1'
LOCK=threading.RLock()
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)

class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    objective:Literal['amount','credited_account','count','incoming','outgoing','mutual','threshold']
    mode:Literal['deterministic','ai_assisted']='deterministic'

class QueueItem(BaseModel):
    id:int;time:str;src:str;dst:str;amount:str;format:str;risk:float
class HistoryItem(BaseModel):
    id:int;time:str;src:str;dst:str;amount:str;format:str
class RiskExplanation(BaseModel):
    id:str;probability:float;margin:float;time:str;contributions:dict[str,float]
    retrospective:bool=False
class CaseResponse(BaseModel):
    anchor:QueueItem;history:list[HistoryItem];score:RiskExplanation
class CoverageResponse(BaseModel):
    required:list[str];supported:list[str];missing:list[str]
class ClaimResponse(BaseModel):
    value:str|int|float;citations:list[str]
class InvestigationResponse(BaseModel):
    disposition:str;slots:dict[str,ClaimResponse];reason:str=''
class InvestigationResultResponse(BaseModel):
    response:InvestigationResponse;trace:list[dict[str,Any]];seconds:float;tokens:int=0
    verified:bool;execution_status:str
    investigation_status:Literal['complete','partial','conflicting','unsupported','unverified']
    coverage:CoverageResponse
class PolicyResponse(BaseModel):
    id:str;text:str
class StoredReportResponse(BaseModel):
    job:str;edge:int;objective:str
    mode:Literal['deterministic','ai_assisted','legacy_unknown']='legacy_unknown'
    provider_mode:Literal['local','recorded_demo']='local'
    legacy_verification:bool|None=None
    created:float;reviewed:bool
    execution_status:str
    investigation_status:Literal['complete','partial','conflicting','unsupported','unverified']
    verification_status:Literal['verified','withheld']
    coverage:CoverageResponse
    result:InvestigationResultResponse
    policy:PolicyResponse
    prediction:float;model:str;evidence:list[dict[str,Any]];scope:str
    reviewTime:float|None=None
class JobResponse(BaseModel):
    job:str|None=None;status:str;execution_status:str|None=None
    mode:Literal['deterministic','ai_assisted']|None=None
    outcome:str|None=None;steps:list[str]=[];done:bool
    error:str|None=None;report:StoredReportResponse|None=None
class RunResponse(BaseModel):
    job:str;mode:Literal['deterministic','ai_assisted']
class CancelResponse(BaseModel):
    requested:bool;status:str
class SearchResponse(BaseModel):
    docs:dict[str,dict[str,Any]];ranks:dict[str,list[str]];threshold:PolicyResponse
class ResearchResponse(BaseModel):
    scores:dict[str,dict[str,Any]];paired:dict[str,Any];systems:dict[str,Any];cases:list[dict[str,Any]]
class BenchmarkResponse(BaseModel):
    question:dict[str,Any];record:dict[str,Any]
class SystemResponse(BaseModel):
    split:dict[str,Any];assets:dict[str,Any];busy:bool;runtime:bool

class BodyLimitMiddleware:
    """Pre-buffer bounded API request bodies so chunked uploads cannot bypass the limit."""
    def __init__(self,app,limit=4096):
        self.app=app
        self.limit=limit

    async def __call__(self,scope,receive,send):
        if (scope['type']!='http' or scope.get('method')!='POST'
                or not scope.get('path','').startswith('/api/')):
            return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[]))
        declared=headers.get(b'content-length')
        if declared is not None:
            if len(declared)>20 or not declared.isdigit() or int(declared)>self.limit:
                response=JSONResponse({'detail':'Request too large'},413)
                return await response(scope,receive,send)
        chunks=[]
        size=0
        while True:
            message=await receive()
            if message['type']=='http.disconnect':
                return
            if message.get('body') or not message.get('more_body',False):
                chunks.append(message)
            size+=len(message.get('body',b''))
            if size>self.limit:
                response=JSONResponse({'detail':'Request too large'},413)
                return await response(scope,receive,send)
            if not message.get('more_body',False):
                break
        index=0
        async def replay():
            nonlocal index
            if index<len(chunks):
                message=chunks[index]
                index+=1
                return message
            return await receive()
        await self.app(scope,replay,send)

app.add_middleware(BodyLimitMiddleware,limit=4096)

@app.middleware('http')
async def guard(request:Request,call_next):
    host=request.headers.get('host')
    if host not in ('127.0.0.1:8765','localhost:8765','testserver','127.0.0.1:8000'):
        return JSONResponse({'detail':'Host rejected'},400)
    origin=request.headers.get('origin')
    if origin is not None and origin not in ('http://127.0.0.1:8765','http://localhost:8765'):
        return JSONResponse({'detail':'Origin rejected'},403)
    if request.url.path.startswith('/api/') and (request.headers.get('x-airie')!='studio' or request.headers.get('sec-fetch-site')!='same-origin'):
        return JSONResponse({'detail':'Local client only'},403)
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
       'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"})
    return response

@lru_cache
def risk():
    return Risk.from_config(runtime_config())

@lru_cache
def queue():
    try:
        with LOCK:
            cfg=runtime_config()['risk_model']
            path=verified_file('.',cfg['prediction_path'],cfg['prediction_sha256'])
            meta=json.loads(path.with_suffix('.json').read_text())
            model_sha=cfg['sha256']
            if (digest(path)!=meta.get('scores') or meta.get('model')!=model_sha
                    or meta.get('inputs',{}).get('configs/split.json')!=digest('configs/split.json')
                    or meta.get('inputs',{}).get('data/base.parquet')!=digest('data/base.parquet')
                    or meta.get('inputs',{}).get('data/graph.parquet')!=digest('data/graph.parquet')):
                raise ValueError('Queue digest mismatch')
            with np.load(path) as scores:
                ids=scores['ids']
                p=scores['p']
            if (ids.ndim!=1 or p.ndim!=1 or len(ids)!=cfg['prediction_rows'] or len(p)!=len(ids)
                    or len(np.unique(ids))!=len(ids) or not np.isfinite(p).all()
                    or np.any((p<0)|(p>1))):
                raise ValueError('Invalid queue prediction alignment')
            bounds=SPLIT['blocks']['sealed']
            db=risk().db
            expected=db.execute('''select id from edges where ts>=?::timestamp and ts<=?::timestamp
                                   order by ts,id''',[bounds['start'],bounds['end']]).fetchnumpy()['id']
            if not np.array_equal(ids,expected):
                raise ValueError('Prediction IDs do not match the locked temporal population')
            rows=db.execute("""select id,ts,src,dst,paid,fmt from edges where
                pc='US Dollar' and rc=pc and src<>dst and ts>=timestamp '2022-09-09'
                and ts<timestamp '2022-09-10' and paid=round(paid,2)""").fetchall()
            prob=dict(zip(ids.tolist(),p.tolist()))
            rows.sort(key=lambda r:(-prob[r[0]],r[0]))
            return {i:dict(id=i,time=str(t)[:16],src=s,dst=d,amount=str(v.quantize(1) if v==int(v) else round(v,2)),
                          format=f,risk=prob[i]) for i,t,s,d,v,f in rows[:250]}
    except (OSError,ValueError,KeyError,TypeError,EOFError,zipfile.BadZipFile,duckdb.Error):
        raise HTTPException(503,'Configured local research assets are unavailable or failed integrity validation') from None

@app.get('/api/queue',response_model=list[QueueItem])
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

def derive_history_facts(db,edge_id,objective,dataset_digest):
    """Exact complete-history facts, with compact receipts instead of raw LLM context."""
    if objective not in ('count','incoming','outgoing','mutual','threshold'):
        return [],{}
    with LOCK:
        anchor=db.execute('select ts,src,dst from edges where id=?',[edge_id]).fetchone()
        if anchor is None:
            raise HTTPException(404,'Transaction not found')
        cutoff,src,dst=anchor
        base="select id from edges where ts<? and pc='US Dollar' and rc=pc"
        facts={}
        evidence=[]
        def receipt(name,where,params,metric,value,row_count):
            query=base+where+" order by id"
            digest=hashlib.sha256(json.dumps([dataset_digest,query,[cutoff.isoformat(),*params]],
                                               separators=(',',':'),default=str).encode()).hexdigest()
            ident=f'AGG-{edge_id}-{name}'
            scope='All matching IBM HI-Small ledger rows strictly before the anchor; matching USD currencies; cent-precision amount for the requested direction.'
            item=dict(id=ident,kind='aggregate_receipt',scope=scope,objective=name,metric=metric,
                      value=str(value),row_count=int(row_count),query_digest=digest,dataset_sha256=dataset_digest,
                      as_of=cutoff.isoformat(),currency='USD',account=src)
            evidence.append(item)
            facts[name]=dict(id=ident,value=str(value),row_count=int(row_count))
        if objective in ('count','outgoing','threshold'):
            op='count' if objective=='count' else 'sum'
            row=db.execute("""select count(*),coalesce(sum(cast(paid*100 as bigint)),0)
                from edges where ts<? and pc='US Dollar' and rc=pc and paid=round(paid,2) and src=?""",
                [cutoff,src]).fetchone()
            value=row[0] if op=='count' else row[1]
            receipt('outgoing_'+op,' and paid=round(paid,2) and src=?',[src],op,value,row[0])
            facts={'outgoing_count' if op=='count' else 'outgoing_total':facts['outgoing_'+op]}
        elif objective=='incoming':
            row=db.execute("""select count(*),coalesce(sum(cast(received*100 as bigint)),0)
                from edges where ts<? and pc='US Dollar' and rc=pc and received=round(received,2) and dst=?""",
                [cutoff,src]).fetchone()
            receipt('incoming_total',' and received=round(received,2) and dst=?',[src],'sum',row[1],row[0])
            facts={'incoming_total':facts['incoming_total']}
        elif objective=='mutual':
            row=db.execute("""select count(*) filter(where src=? and dst=?),
                       count(*) filter(where src=? and dst=?)
                from edges where ts<? and pc='US Dollar' and rc=pc and paid=round(paid,2)
                  and ((src=? and dst=?) or (src=? and dst=?))""",
                [src,dst,dst,src,cutoff,src,dst,dst,src]).fetchone()
            if src==dst:
                row=(row[0],0)
            value='yes' if row[0]>0 and row[1]>0 else 'no'
            receipt('mutual',' and paid=round(paid,2) and ((src=? and dst=?) or (src=? and dst=?))',
                    [src,dst,dst,src],'reciprocal',value,row[0]+row[1])
            facts={'mutual':facts['mutual']}
    return evidence,facts

def analytical_evidence(edge_id,objective):
    asset=json.loads(Path('configs/assets.json').read_text())['assets'][0]['files'][0]['sha256']
    return derive_history_facts(risk().db,edge_id,objective,asset)

@app.get('/api/case/{i}',response_model=CaseResponse)
def case(i:int):
    try:
        return details(i)
    except HTTPException:
        raise
    except (OSError,ValueError,KeyError,duckdb.Error):
        raise HTTPException(503,'Configured local case data are unavailable or invalid') from None

from decimal import Decimal
from airie.agent import investigate
from airie.inference import Runtime
from airie.retrieval import Encoder
from airie.policies import policies
from airie.tools import OBJECTIVE_TEXT

REPORTS=ROOT/'reports'
JOBS={}
RUN=threading.Lock()
OBJECTIVES=OBJECTIVE_TEXT
POLICY=dict(id='review-usd-v1',text='Fictional research policy a1f1e0000001 v1. USD review threshold in cents = 1000000.')
def scoped(d,objective):
    def transfer(r):
        minute=int((datetime.fromisoformat(r['time'])-datetime(2022,1,1)).total_seconds()//60)
        return dict(id='TX-'+str(r['id']),sender=r['src'],receiver=r['dst'],minute=minute,
            cents=int(Decimal(r['amount'])*100),currency='USD')
    return dict(id=str(d['anchor']['id']),anchor=transfer(d['anchor']),records=list(map(transfer,d['history'])),
         objective_id=objective,objective=OBJECTIVES[objective],policies=[POLICY],untrusted_note='')

@lru_cache
def encoder():
    return Encoder()

def save(report):
    REPORTS.mkdir(exist_ok=True)
    path=REPORTS/(report['job']+'.json')
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(report))
    tmp.replace(path)

def stored_report(value):
    """Validate current reports and label pre-contract reports conservatively."""
    if not isinstance(value,dict):
        raise ValueError('Saved report must be an object')
    report=dict(value)
    result=report.get('result')
    if not isinstance(result,dict) or not isinstance(result.get('response'),dict):
        raise ValueError('Saved report has no structured result')
    top_contract=('execution_status','investigation_status','coverage','verification_status')
    result_contract=('execution_status','investigation_status','coverage')
    legacy=(any(name not in report for name in top_contract)
            or any(name not in result for name in result_contract))
    if legacy:
        previous=result.get('verified')
        report['legacy_verification']=previous if isinstance(previous,bool) else None
        if report.get('mode') not in ('deterministic','ai_assisted'):
            report['mode']='legacy_unknown'
        # Older records lack part of the status contract. Preserve any recorded
        # coverage and facts, but do not infer a complete result from one legacy flag.
        prior=report.get('coverage',result.get('coverage'))
        coverage=(prior if isinstance(prior,dict)
                  and all(isinstance(prior.get(key),list)
                          and all(isinstance(item,str) for item in prior[key])
                          for key in ('required','supported','missing'))
                  else {'required':[],'supported':[],'missing':[]})
        execution=report.get('execution_status') or result.get('execution_status') or 'succeeded'
        report.update(execution_status=execution,investigation_status='unverified',
                      verification_status='withheld',coverage=coverage)
        result.update(execution_status=execution,investigation_status='unverified',
                      coverage=coverage,verified=False)
        report['result']=result
    parsed=StoredReportResponse.model_validate(report)
    if not legacy:
        result=parsed.result
        verified=parsed.verification_status=='verified'
        if (verified!=result.verified or verified!=(parsed.investigation_status=='complete')
                or parsed.investigation_status!=result.investigation_status
                or parsed.execution_status!=result.execution_status or parsed.coverage!=result.coverage):
            raise ValueError('Inconsistent investigation status')
        if verified:
            required=parsed.coverage.required
            if (not required or parsed.coverage.missing or result.response.disposition!='answer'
                    or parsed.execution_status!='succeeded'
                    or sorted(required)!=sorted(parsed.coverage.supported)
                    or sorted(required)!=sorted(result.response.slots)):
                raise ValueError('Incomplete stored verification')
    return parsed

def worker(job,i,objective,mode='deterministic'):
    state,stop=JOBS[job]
    try:
        state['status']='Preparing investigation'
        state['mode']=mode
        if stop.is_set():
            raise InterruptedError()
        data=details(i)
        case=scoped(data,objective)
        case['derived_evidence'],case['derived_facts']=analytical_evidence(i,objective)
        def observe(event):
            if event['kind']=='tool':
                state['steps'].append(event['tool'])
            if event['kind']=='repair':
                state['steps'].append('Plan repair')
        if mode=='deterministic':
            state['status']='Running deterministic investigation'
            result=investigate(case,'S0',cancel=stop.is_set,on_step=observe)
        else:
            with Runtime(2) as rt:
                state['status']='Gathering evidence with Qwen 7B'
                result=investigate(case,'S4',rt,cancel=stop.is_set,on_step=observe)
        if stop.is_set():
            raise InterruptedError()
        if (case['derived_evidence'],case['derived_facts'])!=analytical_evidence(i,objective):
            raise ValueError('Receipt no longer agrees with ledger')
        report=dict(job=job,edge=i,objective=case['objective'],mode=mode,provider_mode='local',created=time.time(),reviewed=False,
            execution_status=result.get('execution_status','succeeded'),
            investigation_status=result.get('investigation_status','unsupported'),
            coverage=result.get('coverage',dict(required=[],supported=[],missing=[])),
            verification_status='verified' if result['verified'] else 'withheld',
            result=result,policy=POLICY,prediction=data['score']['probability'],model=data['score']['id'],
            evidence=[data['anchor'],*data['history'],*case['derived_evidence'],POLICY],scope='Anchor and history list are a 20-row display preview. Aggregate and reciprocal checks use all eligible ledger rows strictly earlier than the anchor timestamp, with matching USD currencies and cent-precision values (paid for outgoing, received for incoming). Aggregate receipt records include row count and a dataset/query/parameter fingerprint.')
        with LOCK:
            if stop.is_set():
                raise InterruptedError()
            save(report)
            state.update(status='Succeeded',execution_status='succeeded',
                         outcome=report['investigation_status'],report=report,done=True)
    except InterruptedError:
        state.update(status='Cancelled',execution_status='cancelled',outcome='not completed')
    except Exception as exc:
        state.update(status='Failed',execution_status='failed',outcome='not completed',error=type(exc).__name__)
    finally:
        with LOCK:
            state['done']=True
        RUN.release()

@app.post('/api/run/{i}',response_model=RunResponse)
def start(i:int,request:Input):
    if i not in queue():
        raise HTTPException(404)
    if not RUN.acquire(blocking=False):
        raise HTTPException(409,'One investigation already active')
    job=uuid.uuid4().hex
    while len(JOBS)>=30:
        JOBS.pop(next(iter(JOBS)))
    JOBS[job]=dict(job=job,status='Starting',mode=request.mode,steps=[],done=False),threading.Event()
    try:
        threading.Thread(target=worker,args=(job,i,request.objective,request.mode),daemon=True).start()
    except RuntimeError:
        JOBS.pop(job,None)
        RUN.release()
        raise HTTPException(503,'Unable to start investigation worker') from None
    return {'job':job,'mode':request.mode}

@app.get('/api/job/{job}',response_model=JobResponse)
def status(job:str):
    if job not in JOBS:
        raise HTTPException(404)
    return JOBS[job][0]

@app.post('/api/cancel/{job}',response_model=CancelResponse)
def cancel(job:str):
    if job not in JOBS:
        raise HTTPException(404)
    with LOCK:
        state,stop=JOBS[job]
        if state['done']:
            return {'requested':False,'status':state['status']}
        stop.set()
        return {'requested':True,'status':'cancellation_requested'}

@app.get('/api/reports',response_model=list[StoredReportResponse])
def reports():
    try:
        return [stored_report(json.loads(p.read_text()))
                for p in sorted(REPORTS.glob('*.json'),key=lambda p:-p.stat().st_mtime)[:100]]
    except (OSError,ValueError,TypeError):
        raise HTTPException(503,'A saved investigation report is malformed or unavailable') from None

@app.post('/api/review/{job}',response_model=StoredReportResponse)
def review(job:str):
    import re
    if not re.fullmatch('[0-9a-f]{32}',job):
        raise HTTPException(404)
    path=REPORTS/(job+'.json')
    if not path.exists():
        raise HTTPException(404)
    with LOCK:
        try:
            report=stored_report(json.loads(path.read_text())).model_dump(by_alias=True)
        except (OSError,ValueError,TypeError):
            raise HTTPException(503,'The saved investigation report is malformed or unavailable') from None
        report.update(reviewed=True,reviewTime=time.time())
        save(report)
    return report

@app.get('/api/search',response_model=SearchResponse)
def search(q:str=''):
    if len(q)>160:
        raise HTTPException(422)
    try:
        index=policies(encoder())
        ranks=index.rank(q) if q.strip() else {}
        return dict(docs=index.docs,ranks=ranks,threshold=POLICY)
    except Exception:
        # Native ONNX exceptions have separate types across runtime versions.
        raise HTTPException(503,'Local evidence retrieval assets are unavailable or invalid') from None
    finally:
        if 'index' in locals():
            index.db.close()

@app.get('/api/research',response_model=ResearchResponse)
def research():
    results=json.loads((ROOT/'final-v1/results.json').read_text())
    scores={}
    for path in FORWARD.glob('*-17-*.json'):
        record=json.loads(path.read_text())
        if 'cohorts' in record:
            scores[path.stem]=record
    cases=[]
    for p in sorted((ROOT/'final-v1/sealed-S4-0').glob('*.json')):
        r=json.loads(p.read_text())
        cases.append(dict(id=r['id'],seconds=r['seconds'],disposition=r.get('response',{}).get('disposition','failed')))
    return dict(scores=scores,paired=json.loads((FORWARD/'paired.json').read_text()),systems=results,cases=cases)

@app.get('/api/benchmark/{case_id}',response_model=BenchmarkResponse)
def benchmark(case_id:str):
    import re
    if not re.fullmatch('[0-9a-f]{12}',case_id):
        raise HTTPException(404)
    path=ROOT/'final-v1/sealed-S4-0'/(case_id+'.json')
    if not path.exists():
        raise HTTPException(404)
    question=next(c for c in map(json.loads,(ROOT/'benchmark/inputs/sealed.jsonl').read_text().splitlines()) if c['id']==case_id)
    return dict(question=question,record=json.loads(path.read_text()))

@app.get('/api/system',response_model=SystemResponse)
def system():
    return dict(split=SPLIT,assets=json.loads(Path('configs/assets.json').read_text()),
        busy=RUN.locked(),runtime=(ROOT/'runtime/bin/llama-server').is_file())
