import React, { useEffect, useState } from 'react'
import { Check, FileText, Play, Search, Download, ArrowUpRight } from 'lucide-react'
import {
  demo,
  api,
  coverageSummary,
  errorText,
  isStoredReport,
  money,
  reportStatusLabel,
  resolveCitation,
} from './client'
import { useData } from './data'
import type {
  CaseDetails as Case,
  JobStatus,
  RunMode,
  SearchResponse,
  StoredReport,
  SystemResponse,
} from './types'
const pct = (v: number) => (v == null ? '—' : (v * 100).toFixed(2) + '%')
function Loading({ error }: { error: string }) {
  return error ? (
    <p role="alert">
      {error} <button onClick={() => location.reload()}>Retry</button>
    </p>
  ) : (
    <p role="status">Loading…</p>
  )
}
function Report({ item }: { item: StoredReport }) {
  const [r, R] = useState(item),
    [err, E] = useState('')
  const [source, S] = useState('')
  const response = r.result.response
  const resolved = source ? resolveCitation(source, r.evidence, r.policy) : undefined
  return (
    <div className="report">
      <div className="bar">
        <b>TX-{r.edge}</b>
        <span>{new Date(r.created * 1000).toLocaleString()}</span>
      </div>
      <p>
        {r.objective.replaceAll('_', ' ')} ·{' '}
        {r.provider_mode === 'recorded_demo'
          ? r.mode === 'ai_assisted'
            ? 'Recorded AI investigation · Qwen 7B · fictional'
            : 'Recorded deterministic · fictional'
          : r.mode === 'deterministic'
            ? 'Deterministic'
            : r.mode === 'ai_assisted'
              ? 'AI-assisted with local Qwen 7B'
              : 'Historical · mode unknown'}
      </p>
      <small>{r.scope}</small>
      {r.legacy_verification !== null && (
        <small>
          Historical verification flag: {r.legacy_verification ? 'recorded true' : 'not recorded'};
          required status metadata is incomplete, so this report is shown as unverified.
        </small>
      )}
      <p>
        Execution · {r.execution_status} / Evidence · {r.verification_status}
      </p>
      <h3 className={r.verification_status}>
        {reportStatusLabel(r.investigation_status)} · {response.disposition}
      </h3>
      {coverageSummary(r.coverage) && <small>{coverageSummary(r.coverage)}</small>}
      {r.investigation_status === 'partial' && r.coverage.missing.includes('threshold') && (
        <p>Threshold not established. A supported total cannot establish a policy outcome.</p>
      )}
      {response.reason && <p>{response.reason}</p>}
      {Object.entries(response.slots).map(([key, v]) => (
        <div key={key} className="fact">
          <b>
            {key} ·{' '}
            {['amount', 'threshold'].includes(key) ||
            (key === 'metric' && ['threshold', 'incoming', 'outgoing'].includes(r.objective)) ||
            (key === 'metric' && /cents/.test(r.objective))
              ? money(Number(v.value) / 100) + ' (' + v.value + ' cents)'
              : v.value}
          </b>
          <div className="chips">
            {v.citations.map((id) => (
              <button key={id} onClick={() => S(id)}>
                {id}
              </button>
            ))}
          </div>
        </div>
      ))}
      {source && (
        <div role="status" className="note">
          <b>{source}</b>
          <br />
          {resolved?.kind === 'transaction'
            ? `${source} · ${resolved.item.time} · ${resolved.item.src} → ${resolved.item.dst} · ${money(resolved.item.amount)}`
            : resolved?.kind === 'aggregate'
              ? `${resolved.item.account} · as of ${resolved.item.as_of} · ${resolved.item.metric} = ${resolved.item.value} · ${resolved.item.scope} · ${resolved.item.row_count} matching rows · query fingerprint ${resolved.item.query_digest} · dataset ${resolved.item.dataset_sha256}`
              : resolved?.kind === 'policy'
                ? resolved.item.text
                : 'Evidence reference unavailable'}
        </div>
      )}
      <p>
        {demo ? 'Illustrative score' : 'Model estimate'} {pct(r.prediction)} ·{' '}
        {r.reviewed ? 'Review recorded' : 'Human review required'}
      </p>
      <details>
        <summary>Required evidence</summary>
        <p>Required · {r.coverage.required.join(', ') || 'Unavailable'}</p>
        <p>Supported · {r.coverage.supported.join(', ') || 'None'}</p>
        <p>Model · {r.model}</p>
      </details>
      <details>
        <summary>Execution trace · {r.result.seconds.toFixed(2)} s</summary>
        {r.result.trace.map((s, i) => (
          <details key={i}>
            <summary>
              {i + 1}. {s.tool || s.kind || 'event'} · {(s.elapsed ?? 0).toFixed(2)} s
            </summary>
            <pre>{JSON.stringify(s, null, 2)}</pre>
          </details>
        ))}
      </details>
      <div className="chips">
        {!demo && (
          <button
            disabled={r.reviewed}
            onClick={() =>
              api<StoredReport>('review/' + r.job, {})
                .then(R)
                .catch((e) => E(errorText(e)))
            }
          >
            <Check />
            {r.reviewed ? 'Reviewed' : 'Mark reviewed'}
          </button>
        )}
        <a
          download={'AIRIE-' + r.job + '.json'}
          href={'data:application/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(r, null, 2))}
        >
          <Download /> Export locally
        </a>
      </div>
      {err && <p role="alert">{err}</p>}
    </div>
  )
}
export function Live({ d, children }: { d: Case; children: React.ReactNode }) {
  const [obj, O] = useState('amount'),
    [mode, M] = useState<RunMode>('deterministic'),
    [job, J] = useState(''),
    [state, S] = useState<JobStatus>({ status: '', done: false }),
    [err, E] = useState(''),
    [busy, B] = useState(false)
  const panel = React.useRef<HTMLElement>(null)
  useEffect(() => {
    if (state.report && panel.current) panel.current.scrollTop = 0
  }, [state.report])
  async function run() {
    E('')
    B(true)
    S({ status: 'Starting', done: false })
    J('')
    try {
      const start = await api<{ job: string; mode: RunMode }>('run/' + d.anchor.id, {
        objective: obj,
        mode,
      })
      J(start.job)
    } catch (e) {
      E(errorText(e))
      B(false)
    }
  }
  useEffect(() => {
    if (!job) return
    let live = true,
      t: number
    const poll = async () => {
      try {
        const v = await api<JobStatus>('job/' + job)
        if (!live) return
        S(v)
        if (v.done) B(false)
        else t = window.setTimeout(poll, 500)
      } catch (e) {
        E(errorText(e))
        B(false)
      }
    }
    poll()
    return () => {
      live = false
      clearTimeout(t)
    }
  }, [job])
  function clear() {
    S({ status: '', done: false })
    J('')
    E('')
  }
  return (
    <aside ref={panel} className="panel">
      {!state.report ? children : null}
      <div className="bar">
        <h2>Investigation</h2>
        <span>{mode === 'deterministic' ? (demo ? 'Recorded' : 'Local') : 'Experimental'}</span>
      </div>
      <label>
        Execution mode
        <select
          aria-label="Investigation mode"
          disabled={busy}
          value={mode}
          onChange={(e) => {
            clear()
            M(e.target.value === 'ai_assisted' ? 'ai_assisted' : 'deterministic')
          }}
        >
          <option value="deterministic">Deterministic (default)</option>
          <option value="ai_assisted">AI-assisted · experimental Qwen 7B</option>
        </select>
      </label>
      <label>
        Objective
        <select
          disabled={busy}
          value={obj}
          onChange={(e) => {
            clear()
            O(e.target.value)
          }}
        >
          <option value="amount">Check transfer amount</option>
          <option value="credited_account">Identify credited account</option>
          <option value="threshold">Compare outflows to policy</option>
          <option value="mutual">Check reciprocal transfers</option>
          <option value="count">Count sender payments</option>
          <option value="incoming">Total incoming payments</option>
          <option value="outgoing">Total outgoing payments</option>
        </select>
      </label>
      <button className="primary" disabled={busy} onClick={run}>
        <Play /> {demo ? 'Replay investigation' : 'Run investigation'}
      </button>
      {busy && !demo && (
        <button
          onClick={() =>
            api<{ requested: boolean }>('cancel/' + job, {})
              .then(() =>
                S((current) => (current.done ? current : { ...current, status: 'Cancelling' })),
              )
              .catch((e) => E(errorText(e)))
          }
          disabled={!job}
        >
          Cancel
        </button>
      )}
      <div role="status">
        {state.status || 'Not started'} {state.steps?.join(' · ')} {state.error}
      </div>
      {err && <p role="alert">{err}</p>}
      {state.report === undefined ? null : isStoredReport(state.report) &&
        state.report.edge === d.anchor.id &&
        state.report.mode === mode ? (
        <Report key={state.report.job} item={state.report} />
      ) : (
        <p role="alert">The investigation response was incomplete or invalid.</p>
      )}
      {state.report ? children : null}
      <section>
        <h2>Evidence ({1 + d.history.length})</h2>
        <small>Anchor and up to 20 prior USD transfers. Simulated data only.</small>
        {[d.anchor, ...d.history].map((e) => (
          <details key={e.id}>
            <summary>
              <FileText /> TX-{e.id} · {money(e.amount)}
            </summary>
            {e.time}
            <br />
            {e.src} → {e.dst}
            <br />
            {e.format}
          </details>
        ))}
      </section>
    </aside>
  )
}
function Sources({ kind, go }: { kind: string; go: (n: number) => void }) {
  const { data, error } = useData<unknown>('reports')
  const [term, set] = useState('')
  if (!data) return <Loading error={error} />
  if (!Array.isArray(data)) return <p role="alert">Invalid reports</p>
  const seen = new Set<string>()
  const items = data.filter(isStoredReport).flatMap((r) =>
    r.evidence.flatMap((item) => {
      if (
        !item ||
        typeof item !== 'object' ||
        'text' in item ||
        'kind' in item !== (kind === 'Receipts')
      )
        return []
      const id = typeof item.id === 'number' ? 'TX-' + item.id : item.id
      const key = r.edge + '-' + id
      if (seen.has(key) || !(key + JSON.stringify(item)).toLowerCase().includes(term.toLowerCase()))
        return []
      seen.add(key)
      return [
        <details key={key}>
          <summary>
            {id} · case TX-{r.edge}
          </summary>
          {'kind' in item ? (
            <p>
              {item.account} · {item.metric} = {item.value} {item.metric === 'sum' ? 'USD cents' : ''} ·{' '}
              {item.row_count} rows as of {item.as_of}
              <br />
              {item.scope}
            </p>
          ) : (
            <p>
              {item.time} · {item.src} → {item.dst} · {money(item.amount)}
            </p>
          )}
          <pre>{JSON.stringify(item, null, 2)}</pre>
          <button onClick={() => go(r.edge)}>
            Open case <ArrowUpRight />
          </button>
        </details>,
      ]
    }),
  )
  return (
    <>
      <p>
        {demo ? 'Fictional recording' : 'Saved report'} evidence · {items.length} matches
      </p>
      <input
        aria-label="Filter evidence"
        placeholder="Account or reference"
        value={term}
        onChange={(e) => set(e.target.value)}
      />
      {items}
    </>
  )
}
export function Evidence({ go }: { go: (i: number) => void }) {
  const [kind, set] = useState('Policies')
  return (
    <article>
      <h1>Evidence Explorer</h1>
      <div className="chips">
        {['Policies', 'Transactions', 'Receipts'].map((k) => (
          <button key={k} aria-pressed={kind === k} onClick={() => set(k)}>
            {k}
          </button>
        ))}
      </div>
      {kind === 'Policies' ? <Policies /> : <Sources key={kind} kind={kind} go={go} />}
    </article>
  )
}
function Policies() {
  const [q, Q] = useState(''),
    [term, T] = useState(''),
    [mode, M] = useState(demo ? 'keyword' : 'hybrid')
  const { data, error } = useData<SearchResponse>('search?q=' + encodeURIComponent(term))
  return (
    <>
      <p>
        {demo
          ? 'Recorded fictional rules · filter by account or policy text. Compare Vale’s two thresholds.'
          : 'Fictional research policies · Version 1'}
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          T(q)
        }}
        className="chips"
      >
        <input
          maxLength={160}
          aria-label="Search policies"
          value={q}
          onChange={(e) => Q(e.target.value)}
          placeholder="Search policies"
        />
        {!demo && (
          <select aria-label="Retrieval method" value={mode} onChange={(e) => M(e.target.value)}>
            <option value="hybrid">Hybrid</option>
            <option value="keyword">Keyword</option>
            <option value="semantic">Semantic</option>
          </select>
        )}
        <button>
          <Search /> Search
        </button>
      </form>
      {!data ? (
        <Loading error={error} />
      ) : (
        <>
          {!(data.ranks[mode] || Object.keys(data.docs)).length && <p>No matches. Try fewer words.</p>}
          {(data.ranks[mode] || Object.keys(data.docs)).map((key: string, i: number) => (
            <section key={key}>
              <small>
                {i + 1} · {key}
              </small>
              <p>{data.docs[key].text}</p>
            </section>
          ))}
          {!demo && (
            <section>
              <small>Case rule · {data.threshold.id}</small>
              <p>{data.threshold.text}</p>
            </section>
          )}
          <p>
            Open <a href="#reports">reports</a> to inspect transaction citations and analytical receipts
            in context.
          </p>
        </>
      )}
    </>
  )
}
export function Reports({ go }: { go: (i: number) => void }) {
  const { data, error } = useData<unknown>('reports')
  const [filter, F] = useState('')
  const all = Array.isArray(data) ? data.filter(isStoredReport) : undefined
  const reports = all?.filter((r) =>
    [r.edge, r.objective, r.mode, r.investigation_status, r.verification_status, r.job]
      .join(' ')
      .toLowerCase()
      .includes(filter.toLowerCase()),
  )
  const malformed = Array.isArray(data) && all?.length !== data.length
  return (
    <article>
      <h1>Report centre</h1>
      <p>
        {demo
          ? 'Fictional recordings · review changes require the local engine.'
          : 'Saved investigations · human review is separate from verification.'}
      </p>
      <input
        aria-label="Filter reports"
        placeholder="ID, mode, objective or status"
        value={filter}
        onChange={(e) => F(e.target.value)}
      />
      {data === undefined ? (
        <Loading error={error} />
      ) : !Array.isArray(data) ? (
        <p role="alert">The report response was invalid.</p>
      ) : !reports?.length && !malformed ? (
        <p>No matching reports.</p>
      ) : (
        <>
          {malformed && (
            <p role="alert">Some saved reports were omitted because their data was malformed.</p>
          )}
          {reports?.map((r) => (
            <details key={r.job} open={reports[0] === r}>
              <summary>
                TX-{r.edge} · {r.objective.replaceAll('_', ' ')} · {r.mode} · {r.investigation_status} ·{' '}
                {r.verification_status}
              </summary>
              <button onClick={() => go(r.edge)}>
                Open case <ArrowUpRight />
              </button>
              <Report item={r} />
            </details>
          ))}
        </>
      )}
    </article>
  )
}
export function System() {
  const { data: d, error } = useData<SystemResponse>('system')
  return (
    <article>
      <h1>System & methodology</h1>
      {!d ? (
        <Loading error={error} />
      ) : (
        <>
          <h2>Local runtime</h2>
          <p>
            llama.cpp ·{' '}
            {d.busy ? 'Investigation active' : d.runtime ? 'Installed · Loads on demand' : 'Unavailable'}{' '}
            · Qwen2.5 7B · Metal · 4,096 tokens
          </p>
          <section>
            <h2>Investigation scope</h2>
            <p>
              IBM AML World HI-Small · externally simulated. Review the 250 highest-scoring
              distinct-account, cent-precision USD transfers on 9 September 2022. Times are simulator
              minutes with no specified time zone. History shows the latest 20 eligible earlier USD
              transfers touching either endpoint. The model uses all recorded currencies and histories. A
              prediction is not proof of wrongdoing.
            </p>
            <p>
              Deterministic execution is the default and uses exact scoped tools without loading a
              generative model. AI-assisted execution is optional and uses bounded local Qwen 7B actions
              over the same objective definitions. A policy comparison uses a fictional USD 10,000
              threshold. {demo ? 'Illustrative score' : 'Model estimate'}s and model-written dispositions
              are not proof. Review every conclusion. No financial or regulatory action is available.
            </p>
          </section>
          <section>
            <h2>Temporal split · {d.split.rows.toLocaleString()} transfers</h2>
            {Object.entries(d.split.blocks).map(([k, v]) => (
              <p key={k}>
                {k} · {v.start} — {v.end} · {v.rows.toLocaleString()} rows
              </p>
            ))}
          </section>
          <h2>Source revisions</h2>
          {d.assets.assets.map((a) => (
            <section key={a.source}>
              <b>{a.source}</b>
              <p>
                {a.licence} · {a.revision}
              </p>
              {a.files.map((f) => (
                <p key={f.path}>
                  {f.path}
                  <br />
                  <small>SHA-256 {f.sha256}</small>
                </p>
              ))}
            </section>
          ))}
        </>
      )}
    </article>
  )
}
