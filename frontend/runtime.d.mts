import type {
  EvidenceRecord,
  AirieDataProvider,
  AggregateReceipt,
  Coverage,
  PolicyEvidence,
  ProviderCapabilities,
  ProviderMode,
  StoredReport,
  Transaction,
} from './types.js'

export declare function api<T>(url: string, payload?: unknown, fetcher?: typeof fetch): Promise<T>
export declare function errorText(error: unknown): string
export declare function money(value: string | number): string
export declare function reportStatusLabel(status: string): string
export declare function coverageSummary(coverage?: Coverage): string
export type CitationResolution =
  | { kind: 'policy'; item: PolicyEvidence }
  | { kind: 'aggregate'; item: AggregateReceipt }
  | { kind: 'transaction'; item: Transaction }
  | { kind: 'unavailable' }
export declare function resolveCitation(
  id: string,
  evidence: EvidenceRecord[],
  policy: PolicyEvidence,
): CitationResolution
export declare function isStoredReport(value: unknown): value is StoredReport
export declare function providerCapabilities(mode: ProviderMode): ProviderCapabilities
