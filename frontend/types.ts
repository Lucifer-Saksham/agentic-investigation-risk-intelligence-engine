export type ObjectiveId='amount'|'credited_account'|'count'|'incoming'|'outgoing'|'mutual'|'threshold'
export type InvestigationStatus='complete'|'partial'|'conflicting'|'unsupported'|'unverified'
export type RunMode='deterministic'|'ai_assisted'
export type StoredMode=RunMode|'legacy_unknown'
export type ProviderMode='local'|'recorded_demo'

export interface Transaction {
 id:number
 time:string
 amount:string
 src:string
 dst:string
 format:string
}
export interface Edge extends Transaction {
 risk:number
}
export interface HistoryEntry extends Transaction {risk?:number}
export interface RiskScore {
 probability:number
 margin:number
 id:string
 contributions:Record<string,number>
}
export interface CaseDetails {anchor:Edge;history:HistoryEntry[];score:RiskScore}
export interface PolicyEvidence {id:string;text:string}
export interface AggregateReceipt {
 id:string
 kind:'aggregate_receipt'
 scope:string
 objective:string
 metric:string
 value:string
 row_count:number
 query_digest:string
 dataset_sha256:string
 as_of:string
 currency:string
 account:string
}
export type EvidenceRecord=Transaction|AggregateReceipt|PolicyEvidence
export interface ReportSlot {value:string|number;citations:string[]}
export interface ReportResponse {
 disposition:string
 slots:Record<string,ReportSlot>
 reason?:string
}
export interface TraceEntry {
 kind?:string
 tool?:string
 elapsed?:number
 [key:string]:unknown
}
export interface InvestigationResult {
 response:ReportResponse
 trace:TraceEntry[]
 seconds:number
 verified:boolean
 execution_status?:string
 investigation_status?:InvestigationStatus
 coverage?:Coverage
 [key:string]:unknown
}
export interface Coverage {required:string[];supported:string[];missing:string[]}
export interface StoredReport {
 job:string
 edge:number
 objective:string
 mode:StoredMode
 provider_mode:ProviderMode
 legacy_verification:boolean|null
 created:number
 reviewed:boolean
 investigation_status:InvestigationStatus
 execution_status:string
 verification_status:'verified'|'withheld'
 coverage:Coverage
 result:InvestigationResult
 policy:PolicyEvidence
 prediction:number
 model:string
 evidence:EvidenceRecord[]
 scope:string
 reviewTime?:number
}
export interface JobStatus {
 job?:string
 status:string
 mode?:RunMode
 execution_status?:string
 outcome?:InvestigationStatus|string
 done:boolean
 steps?:string[]
 error?:string
 report?:unknown
}
export interface SearchResponse {
 docs:Record<string,{text:string}>
 ranks:Record<string,string[]>
 threshold:PolicyEvidence
}
export interface SystemAssetFile {path:string;sha256:string}
export interface SystemAsset {source:string;licence:string;revision:string;files:SystemAssetFile[]}
export interface SystemResponse {
 split:{rows:number;blocks:Record<string,{start:string;end:string;rows:number}>}
 assets:{assets:SystemAsset[]}
 busy:boolean
 runtime:boolean
}
export interface ResearchModel {
 model:string
 cohorts:{all:{ap:number;auc:number;budgets:Record<string,{recall:number}>}}
}
export interface ResearchCase {id:string;seconds:number;disposition:string}
export interface ResearchResponse {
 scores:Record<string,ResearchModel>
 cases:ResearchCase[]
 paired:unknown
 systems:unknown
}

export interface ProviderCapabilities {
 livePredictions:boolean
 liveHistoricalQueries:boolean
 liveRetrieval:boolean
 liveInference:boolean
 recordedInvestigationResults:boolean
 reportPersistence:boolean
}
export interface AirieDataProvider {
 readonly mode:ProviderMode
 readonly capabilities:ProviderCapabilities
 request<T>(path:string,payload?:unknown):Promise<T>
}
export interface RecordedDemoFixture {
 schema_version:1
 provider_mode:'recorded_demo'
 capabilities:ProviderCapabilities
 queue:Edge[]
 cases:Record<string,CaseDetails>
 reports:StoredReport[]
 search:SearchResponse
 research?:ResearchResponse
}
