const labels={
 complete:'Verified complete',
 partial:'Partial evidence',
 conflicting:'Conflicting evidence',
 unsupported:'Unsupported result',
 unverified:'Unverified result'
}

export async function api(url,payload,fetcher=globalThis.fetch){
 const path=String(url)
 const response=await fetcher('/api/'+path,{
  headers:{'X-AIRIE':'studio','Content-Type':'application/json'},
  ...(payload===undefined?{}:{method:'POST',body:JSON.stringify(payload)})
 })
 if(!response.ok)throw new Error('Unable to load '+path.split('/')[0]+' ('+response.status+')')
 try{return await response.json()}
 catch{throw new Error('Invalid response from '+path.split('/')[0])}
}

export function errorText(error){
 return error instanceof Error?error.message:'Unexpected request failure'
}

export function money(value){
 const amount=Number(value)
 return Number.isFinite(amount)
  ?'USD '+amount.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
  :'USD —'
}

export function reportStatusLabel(status){return labels[status]||labels.unverified}

export function coverageSummary(coverage){
 if(!coverage||!Array.isArray(coverage.required)||!Array.isArray(coverage.supported)
   ||!Array.isArray(coverage.missing)||coverage.required.length===0)return ''
 return `Factual coverage · ${coverage.supported.length}/${coverage.required.length} required fields supported`
  +(coverage.missing.length?` · missing ${coverage.missing.join(', ')}`:'')
}

export function resolveCitation(id,evidence,policy){
 if(typeof id!=='string'||!Array.isArray(evidence))return {kind:'unavailable'}
 if(policy&&id===policy.id)return {kind:'policy',item:policy}
 const receipt=evidence.find(item=>item&&item.kind==='aggregate_receipt'&&item.id===id)
 if(receipt)return {kind:'aggregate',item:receipt}
 const rule=evidence.find(item=>item?.id===id&&typeof item.text==="string")
 if(rule)return {kind:"policy",item:rule}
 const transaction=evidence.find(item=>item&&Number.isSafeInteger(item.id)&&`TX-${item.id}`===id)
 if(transaction)return {kind:'transaction',item:transaction}
 return {kind:'unavailable'}
}

function record(value){return value!==null&&typeof value==='object'&&!Array.isArray(value)}
export function isStoredReport(value){
 if(!record(value)||typeof value.job!=='string'||!Number.isSafeInteger(value.edge)
   ||typeof value.objective!=='string'||!['deterministic','ai_assisted','legacy_unknown'].includes(value.mode)
   ||!['local','recorded_demo'].includes(value.provider_mode)
   ||!(value.legacy_verification===null||typeof value.legacy_verification==='boolean')
   ||!Number.isFinite(value.created)||typeof value.reviewed!=='boolean'
   ||!['complete','partial','conflicting','unsupported','unverified'].includes(value.investigation_status)
   ||typeof value.execution_status!=='string'||!['verified','withheld'].includes(value.verification_status)
   ||!record(value.coverage)||!Array.isArray(value.coverage.required)
   ||!Array.isArray(value.coverage.supported)||!Array.isArray(value.coverage.missing)
   ||!record(value.result)||!record(value.result.response)
   ||typeof value.result.response.disposition!=='string'||!record(value.result.response.slots)
   ||!Array.isArray(value.result.trace)||!Number.isFinite(value.result.seconds)
   ||typeof value.result.verified!=='boolean'||!Array.isArray(value.evidence)
   ||!record(value.policy)||typeof value.policy.id!=='string'||typeof value.policy.text!=='string'
   ||!Number.isFinite(value.prediction)||typeof value.model!=='string'||typeof value.scope!=='string')return false
 for(const slot of Object.values(value.result.response.slots)){
  if(!record(slot)||!['string','number'].includes(typeof slot.value)
    ||!Array.isArray(slot.citations)||!slot.citations.every(id=>typeof id==='string'))return false
 }
 return true
}

export function providerCapabilities(mode){
 if(mode==='local')return {
  livePredictions:true,liveHistoricalQueries:true,liveRetrieval:true,liveInference:true,
  recordedInvestigationResults:false,reportPersistence:true
 }
 if(mode==='recorded_demo')return {
  livePredictions:false,liveHistoricalQueries:false,liveRetrieval:false,liveInference:false,
  recordedInvestigationResults:true,reportPersistence:false
 }
 throw new TypeError('Unsupported AIRIE data-provider mode')
}
