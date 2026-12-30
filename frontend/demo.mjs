import { providerCapabilities, isStoredReport, resolveCitation } from './runtime.mjs'

export function createDemo({ cases, reports, docs }) {
  const queue = Object.values(cases)
    .map((c) => c.anchor)
    .sort((a, b) => b.risk - a.risk)
  const capabilities = providerCapabilities('recorded_demo')
  const ids = new Set()
  for (const { anchor: a, history, score } of Object.values(cases)) {
    if (
      cases[a.id]?.anchor !== a ||
      a.risk !== score.probability ||
      !(a.risk >= 0 && a.risk <= 1) ||
      Math.abs(score.margin - Object.values(score.contributions).reduce((a, b) => a + b, 0)) > 1e-8
    )
      throw Error('Invalid fictional score')
    for (const t of [a, ...history]) {
      if (
        !Number.isSafeInteger(t.id) ||
        ids.has(t.id) ||
        !/^\d+\.\d\d$/.test(t.amount) ||
        !Number.isFinite(Date.parse(t.time.replace(' ', 'T') + 'Z')) ||
        !t.src.startsWith('N:') ||
        !t.dst.startsWith('N:') ||
        (t !== a && (t.time >= a.time || ![a.src, a.dst].some((n) => t.src === n || t.dst === n)))
      )
        throw Error('Invalid fictional ledger')
      ids.add(t.id)
    }
  }
  const jobs = new Map()
  for (const r of reports) {
    const c = cases[r.edge]
    if (
      !isStoredReport(r) ||
      !c ||
      r.prediction !== c.anchor.risk ||
      r.provider_mode !== 'recorded_demo' ||
      jobs.has(r.job) ||
      r.job !==
        'demo-' + r.edge + '-' + (r.mode === 'deterministic' ? 'S0' : 'S4') + '-' + r.objective ||
      r.result.verified !== (r.verification_status === 'verified') ||
      r.result.verified !== (r.investigation_status === 'complete') ||
      r.investigation_status !== r.result.investigation_status
    )
      throw Error('Invalid recording')
    for (const slot of Object.values(r.result.response.slots))
      for (const id of slot.citations) {
        if (resolveCitation(id, r.evidence, r.policy).kind === 'unavailable')
          throw Error('Unknown demo citation')
      }
    jobs.set(r.job, r)
  }
  const search = { docs, ranks: { keyword: Object.keys(docs) }, threshold: { id: '', text: '' } }
  const fixture = {
    schema_version: 1,
    provider_mode: 'recorded_demo',
    capabilities,
    queue,
    cases,
    reports,
    search,
  }
  return {
    fixture,
    async request(path, payload) {
      if (path === 'queue') return queue
      if (path === 'reports') return reports
      if (path.startsWith('search?q=')) {
        const term = decodeURIComponent(path.slice(9)).trim().toLowerCase()
        return {
          ...search,
          ranks: {
            keyword: Object.keys(docs).filter((k) =>
              (k + ' ' + docs[k].text).toLowerCase().includes(term),
            ),
          },
        }
      }
      const [route, id] = path.split('/')
      if (route === 'case' && Object.hasOwn(cases, id)) return cases[id]
      if (route === 'run' && ['ai_assisted', 'deterministic'].includes(payload?.mode)) {
        const job =
          'demo-' + id + '-' + (payload.mode === 'deterministic' ? 'S0' : 'S4') + '-' + payload.objective
        if (jobs.has(job)) return { job, mode: payload.mode }
      }
      if (route === 'job' && jobs.has(id))
        return { status: 'Recorded execution · succeeded', done: true, report: jobs.get(id) }
      throw Error('Unavailable in the fictional demo. Live tools require the local engine.')
    },
  }
}
