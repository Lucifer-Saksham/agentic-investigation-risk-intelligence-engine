import test from 'node:test'
import assert from 'node:assert/strict'
import {api,coverageSummary,isStoredReport,money,providerCapabilities,reportStatusLabel,resolveCitation} from './runtime.mjs'

test('API client serializes requests and parses JSON responses',async()=>{
 let captured
 const value=await api('run/12',{objective:'amount'},async(url,init)=>{
  captured={url,init}
  return {ok:true,json:async()=>({job:'abc'})}
 })
 assert.deepEqual(value,{job:'abc'})
 assert.equal(captured.url,'/api/run/12')
 assert.equal(captured.init.method,'POST')
 assert.equal(captured.init.body,'{"objective":"amount"}')
})

test('API client reports HTTP errors and malformed JSON',async()=>{
 await assert.rejects(api('queue',undefined,async()=>({ok:false,status:503})),/Unable to load queue \(503\)/)
 await assert.rejects(api('reports',undefined,async()=>({ok:true,json:async()=>{throw new SyntaxError('bad')}})),/Invalid response from reports/)
})

test('investigation statuses keep complete, partial and adverse outcomes distinct',()=>{
 assert.equal(reportStatusLabel('complete'),'Verified complete')
 assert.equal(reportStatusLabel('partial'),'Partial evidence')
 assert.equal(reportStatusLabel('conflicting'),'Conflicting evidence')
 assert.equal(reportStatusLabel('unsupported'),'Unsupported result')
 assert.equal(reportStatusLabel('mystery'),'Unverified result')
 assert.equal(coverageSummary({required:['metric','threshold'],supported:['metric'],missing:['threshold']}),
  'Factual coverage · 1/2 required fields supported · missing threshold')
 assert.equal(coverageSummary({required:[],supported:[],missing:[]}), '')
})

test('citation resolution requires exact identifiers and never falls back to policy text',()=>{
 const policy={id:'policy-1',text:'Fictional rule'}
 const receipt={id:'AGG-3-outgoing',kind:'aggregate_receipt',scope:'all prior USD',row_count:33}
 const tx={id:12,time:'2022-01-01 00:00',src:'a',dst:'b',amount:'1.00'}
 const evidence=[tx,receipt]
 assert.equal(resolveCitation('policy-1',evidence,policy).kind,'policy')
 assert.equal(resolveCitation(receipt.id,evidence,policy).kind,'aggregate')
 assert.equal(resolveCitation('TX-12',evidence,policy).kind,'transaction')
 assert.equal(resolveCitation('unrecognized',evidence,policy).kind,'unavailable')
 assert.equal(resolveCitation('TX-999',evidence,policy).kind,'unavailable')
})

test('stored report shape rejects malformed evidence and accepts partial reports',()=>{
 const report={job:'a'.repeat(32),edge:12,objective:'outgoing',mode:'deterministic',provider_mode:'local',legacy_verification:null,created:1,reviewed:false,
  investigation_status:'partial',execution_status:'succeeded',verification_status:'withheld',
  coverage:{required:['metric'],supported:['metric'],missing:[]},prediction:.5,model:'risk/test',scope:'bounded',
  result:{response:{disposition:'missing',slots:{metric:{value:'12',citations:['AGG-12']}}},trace:[],seconds:.1,verified:false},
  policy:{id:'p',text:'rule'},evidence:[]}
 assert.equal(isStoredReport(report),true)
 const recorded={...report,mode:'ai_assisted',provider_mode:'recorded_demo'}
 assert.equal(isStoredReport(recorded),true)
 assert.equal(isStoredReport({...recorded,provider_mode:'remote'}),false)
 const legacy={...report,mode:'legacy_unknown',legacy_verification:true,investigation_status:'unverified',coverage:{required:[],supported:[],missing:[]}}
 assert.equal(isStoredReport(legacy),true)
 assert.equal(isStoredReport({...legacy,legacy_verification:'true'}),false)
 assert.equal(isStoredReport({...report,result:{...report.result,response:{disposition:'answer',slots:{metric:{value:'12',citations:[4]}}}}}),false)
 assert.equal(isStoredReport({...report,result:{response:{disposition:'answer',slots:{}}}}),false)
})

test('local and recorded-demo provider capabilities cannot be confused',()=>{
 const local=providerCapabilities('local')
 const demo=providerCapabilities('recorded_demo')
 assert.equal(local.liveInference,true)
 assert.equal(local.liveHistoricalQueries,true)
 assert.equal(demo.liveInference,false)
 assert.equal(demo.livePredictions,false)
 assert.equal(demo.liveHistoricalQueries,false)
 assert.equal(demo.liveRetrieval,false)
 assert.equal(demo.recordedInvestigationResults,true)
 assert.equal(demo.reportPersistence,false)
 assert.throws(()=>providerCapabilities('remote'),/Unsupported AIRIE data-provider mode/)
})

test('money formatting rejects non-finite amounts',()=>{
 assert.equal(money('1234.5'),'USD 1,234.50')
 assert.equal(money('not-a-number'),'USD —')
})
