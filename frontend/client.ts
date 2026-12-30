import { api as apiRequest, providerCapabilities } from './runtime.mjs'
import type { AirieDataProvider } from './types.js'

export {
  coverageSummary,
  errorText,
  isStoredReport,
  money,
  reportStatusLabel,
  resolveCitation,
} from './runtime.mjs'

export const localProvider: AirieDataProvider = {
  mode: 'local',
  capabilities: providerCapabilities('local'),
  request: apiRequest,
}

import { createDemo } from './demo.mjs'
export const demo = import.meta.env.MODE === 'demo'
let recording: ReturnType<typeof createDemo> | undefined
const provider: AirieDataProvider = demo
  ? {
      mode: 'recorded_demo',
      capabilities: providerCapabilities('recorded_demo'),
      async request<T>(path: string, payload?: unknown) {
        recording ??= createDemo((await import('./recordings.json')).default)
        return recording.request<T>(path, payload)
      },
    }
  : localProvider
export function api<T>(path: string, payload?: unknown) {
  return provider.request<T>(path, payload)
}
