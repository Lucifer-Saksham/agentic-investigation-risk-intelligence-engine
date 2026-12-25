import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Sun,Moon,Monitor,Search,Landmark,ZoomIn,ZoomOut,Maximize,Minimize,Play,Check,FileText,Bot,X,PanelLeft} from 'lucide-react'
import './style.css'
import {Evidence,Live,Reports,System} from './extra'
const useData=(path:string)=>{const [data,D]=useState<any>(),[error,E]=useState('');useEffect(()=>{let live=true;api(path).then(v=>{if(live)D(v)}).catch((e:any)=>{if(live)E(e.message)});return()=>{live=false}},[path]);return {data,error}}
const pct=(v:number)=>v==null?'—':(v*100).toFixed(2)+'%'
export type Edge={id:number,time:string,amount:string,src:string,dst:string,format:string,risk:number}
export type Case={anchor:Edge,history:Edge[],score:{probability:number,margin:number,id:string,contributions:Record<string,number>}}
export const money=(v:string)=>'USD '+Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
export async function api<T>(url:string,payload?:unknown):Promise<T>{
 const r=await fetch('/api/'+url,{headers:{'X-AIRIE':'studio','Sec-Fetch-Site':'same-origin','Content-Type':'application/json'},...(payload===undefined?{}:{method:'POST',body:JSON.stringify(payload)})})
 if(!r.ok)throw Error('Unable to load '+url.split('/')[0]+' ('+r.status+')')
 return r.json()
}
const account=(s:string)=>s.split(':')[1]
function Network({d}:{d:Case}){
 const a=d.anchor
 const [focus,setFocus]=useState(''),[zoom,Z]=useState(1),[max,M]=useState(false),[limit,L]=useState(8),[hours,H]=useState(0),[edge,E]=useState<Edge>()
 const recent=d.history.filter(e=>!hours||Date.parse(a.time.replace(' ','T')+'Z')-Date.parse(e.time.replace(' ','T')+'Z')<=hours*36e5)
 const nodes=[a.src,a.dst],seen=new Set(nodes)
 const xy=new Map<string,number[]>([[a.src,[231,157]],[a.dst,[529,157]]])
 for(const [j,key] of nodes.entries()){
  const side:string[]=[]
  for(const e of recent){
   const other=e.src===key?e.dst:e.dst===key?e.src:''
   if(other&&!seen.has(other)&&side.length<Math.min(limit,6)){side.push(other);seen.add(other)}
  }
  side.forEach((s,i)=>xy.set(s,[j?674:86,side.length===1?157:35+i*236/(side.length-1)]))
 }
 const links=recent.filter(r=>xy.has(r.src)&&xy.has(r.dst))
 const filtered=[a,...recent].filter(e=>!focus||e.src===focus||e.dst===focus)
 const pick=(s:string)=>{setFocus(s===focus?'':s);E(undefined)}
 return <><section className={max?'expanded':''} onKeyDown={e=>{if(e.key==='Escape')M(false)}}>
 <div className="bar"><h2>Transfer network</h2><div className="controls">
 <button aria-label="Zoom in" onClick={()=>Z(Math.min(2,zoom+.25))}><ZoomIn/></button>
 <button aria-label="Zoom out" onClick={()=>Z(Math.max(.75,zoom-.25))}><ZoomOut/></button>
 <button aria-label="Fit network" onClick={()=>Z(1)}><Minimize/></button>
 <button aria-label="Expand network" onClick={()=>M(!max)}>{max?<X/>:<Maximize/>}</button></div></div>
 <div className="grid"><svg viewBox="0 0 760 315" width={zoom*100+'%'} role="group" aria-label="Directed transfers. Select an account to filter the table.">
 <defs>{['muted','accent'].map(k=><marker key={k} id={k} markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill={'var(--'+k+')'}/></marker>)}</defs>
 {links.map((r,i)=>{
 const [x,y]=xy.get(r.src)!,[u,v]=xy.get(r.dst)!,dx=u-x,dy=v-y,len=Math.hypot(dx,dy)||1
 const k=nodes.includes(r.src)?59:12,l=nodes.includes(r.dst)?61:13
 const path=r.src===r.dst?'M'+(x-22)+' '+(y-53)+'c-25 -61 70 -61 44 0':
 'M'+(x+dx*k/len)+' '+(y+dy*k/len)+' Q'+(x+u)/2+' '+((y+v)/2+((i%5)-2)*10)+' '+(u-dx*l/len)+' '+(v-dy*l/len)
 const active=edge?.id===r.id
 return <g key={r.id} onClick={()=>E(r)} className="hit"><title>{'TX-'+r.id+' · '+money(r.amount)}</title><path d={path} fill="none" stroke={active?'var(--accent)':'var(--muted)'} strokeWidth={active?3:1.6} markerEnd="url(#muted)"/><path d={path} fill="none" stroke="transparent" strokeWidth="10"/></g>})}
 <path d="M295 157H463" stroke="var(--accent)" strokeWidth="4" markerEnd="url(#accent)"/>
 <text x="380" y="140">TX-{a.id}</text><text x="380" y="181">{money(a.amount)}</text>
 {Array.from(xy).map(([key,[x,y]])=>{
 const main=nodes.includes(key),color=key===a.src?'var(--accent)':'var(--blue)'
 return <g key={key} className="hit" tabIndex={0} role="button" aria-label={'Filter '+key} onClick={()=>pick(key)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' ')pick(key)}} transform={'translate('+x+','+y+')'}>
 <title>{key}</title><circle r={main?57:10} fill={main?'var(--bg)':'var(--blue)'} stroke={key===focus?'var(--text)':color} strokeWidth={key===focus?6:3}/>
 {main&&<Landmark x="-16" y="-32" size={32}/>}<text y={main?23:29}>{account(key)}</text>{main&&<text y="81">{key===a.src?'Sender':'Receiver'}</text>}
 </g>})}
 </svg></div>
 <div className="bar mini"><span>{links.length} of {recent.length} prior transfers drawn</span>
 <select aria-label="History interval" value={hours} onChange={e=>{H(+e.target.value);setFocus('');E(undefined)}}><option value="0">All history shown</option><option value="24">Last 24 hours</option><option value="1">Last hour</option></select>
 <button onClick={()=>L(limit===3?6:3)}>{limit===3?'Expand':'Limit'} nodes</button></div>
 </section>
 <div className="bar"><h2>Transfers ({filtered.length})</h2>{focus&&<button onClick={()=>pick(focus)}>{focus} <X/></button>}</div>
 {edge&&<aside className="note"><button aria-label="Close transfer" onClick={()=>E(undefined)}><X/></button>TX-{edge.id} · {edge.format} · {money(edge.amount)}<br/>{edge.src} → {edge.dst} · {edge.time}</aside>}
 <div className="scroll"><table><thead><tr><th>Time</th><th>From</th><th>To</th><th>Amount</th></tr></thead><tbody>{filtered.map(r=><tr className={edge?.id===r.id?'selected':''} key={r.id}><td><button onClick={()=>E(r)}>{r.time}</button></td><td><button onClick={()=>pick(r.src)}>{account(r.src)}</button></td><td><button onClick={()=>pick(r.dst)}>{account(r.dst)}</button></td><td>{money(r.amount)}</td></tr>)}</tbody></table></div>
 {!filtered.length&&<p>No records for this interval.</p>}</>
}
function Drivers({d}:{d:Case}){
 const entries=Object.entries(d.score.contributions).filter(([k])=>k!=='bias').sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
 return <section><h2>Risk drivers</h2>{entries.slice(0,6).map(([k,v])=><div className="driver" key={k}><span>{k.replaceAll('_',' ')}</span><div><i style={{width:Math.abs(v/entries[0][1])*50+'%',...(v>=0?{left:'50%'}:{right:'50%',background:'var(--red)'})}}/></div><strong>{v>=0?'+':''}{v.toFixed(2)}</strong></div>)}<small>Top contributions to the raw model margin</small></section>
}
function Inspector({d}:{d:Case}){
 return <aside className="panel"><div className="bar"><h2>Investigation</h2><span><Bot/> Qwen 7B · Local</span></div><label>Objective<select><option>Review transfer amount</option></select></label><button className="primary" disabled><Play/> Run investigation</button>
 <Drivers d={d}/><section><h2>Evidence</h2>{[d.anchor,...d.history.slice(0,3)].map(e=><p key={e.id}><FileText/> TX-{e.id} · {money(e.amount)}</p>)}</section></aside>
}
function Research(){
 const pct=(v:number)=>v==null?'—':(v*100).toFixed(2)+'%'
 const {data,error}=useData('research')
 return <article><h1>Research laboratory</h1><p>Sealed evaluation · synthetic transactions · results frozen</p>{!data?<p role="status">{error||'Loading research…'}</p>:<><section><h2>Predictive models</h2><div className="scroll"><table><thead><tr><th>Model</th><th>Forward AP</th><th>ROC AUC</th><th>Recall at daily 0.5%</th></tr></thead><tbody>{Object.values(data.scores).map((m:any)=><tr key={m.model}><td>{m.model}</td><td>{m.cohorts.all.ap.toFixed(4)}</td><td>{m.cohorts.all.auc.toFixed(4)}</td><td>{pct(m.cohorts.all.budgets['50'].recall)}</td></tr>)}</tbody></table></div><p>Graph gains are concentrated among known accounts. The sparse end period strongly affects pooled averages.</p></section><section><h2>Sealed agent cases · {data.cases.length}</h2>{data.cases.map((c:any)=><details key={c.id}><summary>{c.id} · {c.disposition} · {c.seconds.toFixed(2)} s</summary><pre>{JSON.stringify(c,null,2)}</pre></details>)}</section></>}</article>
}
function App(){
 const [page,P]=useState('Studio'),[light,T]=useState(false),[queue,Q]=useState<Edge[]>([]),[id,I]=useState(0),[d,D]=useState<Case>(),[error,Err]=useState(''),[q,S]=useState(''),[sort,B]=useState('risk'),[open,O]=useState(false)
 useEffect(()=>{api<Edge[]>('queue').then(rows=>{Q(rows);I(rows[1]?.id||rows[0]?.id)}).catch(e=>Err(e.message))},[])
 useEffect(()=>{if(!id)return;let live=true;D(undefined);api<Case>('case/'+id).then(c=>{if(live)D(c)}).catch(e=>{if(live)Err(e.message)});return()=>{live=false}},[id])
 const filtered=queue.filter(r=>[r.src,r.dst,'TX-'+r.id,r.format].join(' ').toLowerCase().includes(q.toLowerCase())).sort((a,b)=>sort==='risk'?b.risk-a.risk:sort==='amount'?+b.amount-+a.amount:b.time.localeCompare(a.time))
 return <div className={light?'app light':'app'}><header><strong><svg width="34" height="28" viewBox="0 0 34 28"><path fill="var(--accent)" d="M0 28L17 0L34 28H26L17 13L8 28ZM13 28L17 21L21 28Z"/></svg>AIRIE</strong><nav>{['Studio','Evidence','Research','Reports','System'].map((s,i)=><button key={s} className={page===s?'active':''} onClick={()=>P(s)}>{s}</button>)}</nav><span><Monitor/> Local</span><button aria-label="Toggle theme" onClick={()=>T(!light)}>{light?<Moon/>:<Sun/>}</button></header>
 {error?<p role="alert">{error} <button onClick={()=>location.reload()}>Retry</button></p>:<div className="studio">
 {page==='Studio'&&<aside className={'queue '+(open?'show':'')}><div className="bar"><h2>Alert queue ({filtered.length})</h2><button className="mobile" onClick={()=>O(false)}>Close</button></div>
 <label className="search"><Search/><input aria-label="Search queue" placeholder="Search transfer, account or format" value={q} onChange={e=>S(e.target.value)}/></label>
 <label className="bar">Sort by<select value={sort} onChange={e=>B(e.target.value)}><option value="risk">Risk (high to low)</option><option value="amount">Amount</option><option value="time">Latest</option></select></label>
 <div className="rows">{filtered.map(e=><button key={e.id} className={id===e.id?'selected':''} onClick={()=>{I(e.id);O(false)}}><b>TX-{e.id}</b><span>{money(e.amount)}</span><div><i style={{width:e.risk*100+'%'}}/></div>{(e.risk*100).toFixed(2)}%</button>)}{!filtered.length&&<p>No matching transfers. <button onClick={()=>S('')}>Clear</button></p>}</div></aside>}
 <main><button className={page==='Studio'?'mobile':''} onClick={()=>O(true)}><PanelLeft/> Alert queue</button>{page==='Evidence'?<Evidence/>:page==='Reports'?<Reports go={i=>{I(i);P('Studio')}}/>:page==='System'?<System/>:page==='Research'?<Research/>:d?<><h1>Investigation studio</h1><div className="meta">Transfer <b>TX-{d.anchor.id}</b>　 |　 Observed {d.anchor.time} · Simulated</div>
 <div className="summary">{[['Amount',money(d.anchor.amount)],['Sender',d.anchor.src],['Receiver',d.anchor.dst]].map(([k,v])=><div key={k}>{k}<b>{v}</b></div>)}</div>
 <Network key={id} d={d}/></>:<p role="status">Loading case…</p>}</main>{page==="Studio"&&d&&<Live key={id} d={d}><Drivers d={d}/></Live>}</div>}
 </div>
}
createRoot(document.getElementById('root')!).render(<App/>)
