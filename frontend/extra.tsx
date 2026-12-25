import React,{useEffect,useState} from 'react'
import {Bot,Check,FileText,Play,Search,Download,ArrowUpRight} from 'lucide-react'
import {api,money,type Case,type Edge} from './src'
type Data=Record<string,any>
const pct=(v:number)=>v==null?'—':(v*100).toFixed(2)+'%'
function useData(path:string){
 const [data,D]=useState<any>(),[error,E]=useState('')
 useEffect(()=>{let live=true;D(undefined);E('');api(path).then(v=>{if(live)D(v)}).catch(e=>{if(live)E(e.message)});return()=>{live=false}},[path])
 return {data,error}
}
function Loading({error}:{error:string}){return error?<p role="alert">{error} <button onClick={()=>location.reload()}>Retry</button></p>:<p role="status">Loading…</p>}
function Report({item}:{item:Data}){
 const [r,R]=useState(item),[err,E]=useState('')
 const [source,S]=useState('')
 const response=r.result.response
 const tx=r.evidence.find((e:Edge)=>'TX-'+e.id===source)
 return <div className="report"><div className="bar"><b>TX-{r.edge}</b><span>{new Date(r.created*1000).toLocaleString()}</span></div>
 <p>{r.objective}</p><small>{r.scope}</small>
 <h3>{r.result.verified?'Supported facts':'Evidence insufficient'} · {response.disposition}</h3>
 {response.reason&&<p>{response.reason}</p>}
 {Object.entries(response.slots).map(([key,v]:[string,any])=><div key={key} className="fact"><b>{key} · {v.value}</b><div className="chips">{v.citations.map((id:string)=><button key={id} onClick={()=>S(id)}>{id}</button>)}</div></div>)}
 {source&&<div className="note">{tx?source+' · '+tx.time+' · '+tx.src+' → '+tx.dst+' · '+money(tx.amount):r.policy.text}</div>}
 <p>Model estimate {pct(r.prediction)} · Human review required</p>
 <details><summary>Execution trace · {r.result.seconds.toFixed(2)} s</summary>{r.result.trace.map((s:Data,i:number)=><details key={i}><summary>{i+1}. {s.tool||s.kind} · {s.elapsed.toFixed(2)} s</summary><pre>{JSON.stringify(s,null,2)}</pre></details>)}</details>
 <div className="chips"><button disabled={r.reviewed} onClick={()=>api<Data>('review/'+r.job,{}).then(R).catch(e=>E(e.message))}><Check/>{r.reviewed?'Reviewed':'Mark reviewed'}</button>
 <a download={'AIRIE-'+r.job+'.json'} href={'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(r,null,2))}><Download/> Export locally</a></div>{err&&<p role="alert">{err}</p>}</div>
}
export function Live({d,children}:{d:Case,children:React.ReactNode}){
 const [obj,O]=useState('amount'),[job,J]=useState(''),[state,S]=useState<Data>({}),[err,E]=useState(''),[busy,B]=useState(false)
 async function run(){
  E('');B(true);S({status:'Starting'});J('')
  try{const start=await api<Data>('run/'+d.anchor.id,{objective:obj});J(start.job)}
  catch(e:any){E(e.message);B(false)}
 }
 useEffect(()=>{if(!job)return;let live=true,t:number
 const poll=async()=>{try{const v=await api<Data>('job/'+job);if(!live)return;S(v);if(v.done)B(false);else t=window.setTimeout(poll,500)}catch(e:any){E(e.message);B(false)}}
 poll();return()=>{live=false;clearTimeout(t)}},[job])
 return <aside className="panel"><div className="bar"><h2>Investigation</h2><span><Bot/> Qwen 7B · Local</span></div>
 <label>Objective<select disabled={busy} value={obj} onChange={e=>O(e.target.value)}><option value="amount">Check transfer amount</option><option value="threshold">Compare outflows to policy</option><option value="mutual">Check reciprocal transfers</option><option value="count">Count sender payments</option><option value="incoming">Total incoming payments</option><option value="outgoing">Total outgoing payments</option></select></label>
 <button className="primary" disabled={busy} onClick={run}><Play/> Run investigation</button>
 {busy&&<button onClick={()=>api('cancel/'+job,{}).then(()=>S({...state,status:'Cancelling'})).catch(e=>E(e.message))} disabled={!job}>Cancel</button>}
 <div role="status">{state.status} {state.steps?.join(' · ')} {state.error}</div>{err&&<p role="alert">{err}</p>}
 {state.report&&<Report key={state.report.job} item={state.report}/>}
 {children}<section><h2>Evidence ({1+d.history.length})</h2>
 <small>Anchor and up to 20 prior USD transfers. Simulated data only.</small>
 {[d.anchor,...d.history].map(e=><details key={e.id}><summary><FileText/> TX-{e.id} · {money(e.amount)}</summary>{e.time}<br/>{e.src} → {e.dst}<br/>{e.format}</details>)}</section></aside>
}
export function Evidence(){
 const [q,Q]=useState(''),[term,T]=useState(''),[mode,M]=useState('hybrid')
 const {data,error}=useData('search?q='+encodeURIComponent(term))
 return <article><h1>Evidence library</h1><p>Fictional research policies · Version 1</p><form onSubmit={e=>{e.preventDefault();T(q)}} className="chips"><input maxLength={160} aria-label="Search policies" value={q} onChange={e=>Q(e.target.value)} placeholder="Search policies"/><select aria-label="Retrieval method" value={mode} onChange={e=>M(e.target.value)}><option value="hybrid">Hybrid</option><option value="keyword">Keyword</option><option value="semantic">Semantic</option></select><button><Search/> Search</button></form>
 {!data?<Loading error={error}/>:<>{!(data.ranks[mode]||Object.keys(data.docs)).length&&<p>No matches. Try fewer words.</p>}{(data.ranks[mode]||Object.keys(data.docs)).map((key:string,i:number)=><section key={key}><small>{i+1} · {key}</small><p>{data.docs[key].text}</p></section>)}<section><small>Case rule · {data.threshold.id}</small><p>{data.threshold.text}</p></section></>}</article>
}
export function Reports({go}:{go:(i:number)=>void}){
 const {data,error}=useData('reports')
 return <article><h1>Report centre</h1>{!data?<Loading error={error}/>:!data.length?<p>No investigations saved. Run a case in Studio.</p>:data.map((r:Data)=><section key={r.job}><button onClick={()=>go(r.edge)}>Open case <ArrowUpRight/></button><Report item={r}/></section>)}</article>
}
export function System(){
 const {data:d,error}=useData('system')
 return <article><h1>System & methodology</h1>{!d?<Loading error={error}/>:<>
 <h2>Local runtime</h2><p>llama.cpp · {d.busy?'Investigation active':d.runtime?'Installed · Loads on demand':'Unavailable'} · Qwen2.5 7B · Metal · 4,096 tokens</p>
 <section><h2>Investigation scope</h2><p>IBM AML World HI-Small · externally simulated. Review the 250 highest-scoring distinct-account, cent-precision USD transfers on 9 September 2022. Times are simulator minutes with no specified time zone. History shows the latest 20 eligible earlier USD transfers touching either endpoint. The model uses all recorded currencies and histories. A prediction is not proof of wrongdoing.</p>
 <p>Each objective runs a constrained local model over the current case. A policy comparison uses a fictional USD 10,000 threshold. Model evidence is shown separately from verified claims. Review every conclusion. No financial or regulatory action is available.</p></section>
 <section><h2>Temporal split · {d.split.rows.toLocaleString()} transfers</h2>{Object.entries(d.split.blocks).map(([k,v]:[string,any])=><p key={k}>{k} · {v.start} — {v.end} · {v.rows.toLocaleString()} rows</p>)}</section>
 <h2>Source revisions</h2>{d.assets.assets.map((a:Data)=><section key={a.source}><b>{a.source}</b><p>{a.licence} · {a.revision}</p>{a.files.map((f:Data)=><p key={f.path}>{f.path}<br/><small>SHA-256 {f.sha256}</small></p>)}</section>)}</>}</article>
}
