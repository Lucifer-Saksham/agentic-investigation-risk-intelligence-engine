import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  BookOpen,
  FileText,
  Network as Graph,
  Search,
  Play,
  PanelLeft,
  ChartColumn,
  Monitor,
  ArrowUpRight,
  X,
} from 'lucide-react'
import './tokens.css'
import './style.css'
import { Evidence, Live, Reports, System } from './extra'
import { Network, Drivers } from './Network'
import { Research, Methodology } from './Research'
import { useData } from './data'
import { demo, money } from './client'
import type { CaseDetails, Edge } from './types'

const pages = [
  'Investigations',
  'Evidence',
  'Reports',
  'Research',
  'Methodology',
  ...(demo ? [] : ['System']),
]
const icons = [Graph, Search, FileText, ChartColumn, BookOpen, Monitor]
import { Showcase, jump } from './Showcase'
const source = 'https://github.com/Lucifer-Saksham/agentic-investigation-risk-intelligence-engine'
const route = () =>
  pages.find((p) => p.toLowerCase() === location.hash.slice(1)) || (demo ? 'Home' : 'Investigations')
function navigate(page: string) {
  location.hash = page.toLowerCase()
}
function preference(key: string) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
function save(key: string, value: string) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* session only */
  }
}
function Appearance() {
  const [value, set] = useState(() => preference('appearance') || 'system')
  useEffect(() => {
    const media = matchMedia('(prefers-color-scheme: dark)')
    const apply = () => {
      document.documentElement.dataset.theme =
        value === 'system' ? (media.matches ? 'dark' : 'light') : value
    }
    apply()
    save('appearance', value)
    media.addEventListener('change', apply)
    return () => media.removeEventListener('change', apply)
  }, [value])
  return (
    <select aria-label="Appearance" value={value} onChange={(e) => set(e.target.value)}>
      <option value="system">System</option>
      <option value="light">Light</option>
      <option value="dark">Dark</option>
    </select>
  )
}
function Brand() {
  return (
    <strong>
      <img alt="" width="30" height="30" src={import.meta.env.BASE_URL + 'mark.svg'} />
      AIRIE
    </strong>
  )
}
function Navigation({ page }: { page: string }) {
  return (
    <nav aria-label="Workspace">
      {pages.map((name, i) => {
        const Icon = icons[i]
        return (
          <button
            key={name}
            aria-current={page === name ? 'page' : undefined}
            className={page === name ? 'active' : ''}
            onClick={() => navigate(name)}
          >
            <Icon />
            {name}
          </button>
        )
      })}
    </nav>
  )
}
function Desk({ id, setId }: { id: number; setId: (n: number) => void }) {
  const { data: rows, error } = useData<Edge[]>('queue')
  const [q, S] = useState(''),
    [sort, B] = useState('risk'),
    [collapsed, C] = useState(false),
    [open, O] = useState(false)
  const filtered = rows
    ?.filter((r) =>
      [r.src, r.dst, 'TX-' + r.id, r.format].join(' ').toLowerCase().includes(q.trim().toLowerCase()),
    )
    .sort((a, b) =>
      sort === 'risk'
        ? b.risk - a.risk
        : sort === 'amount'
          ? +b.amount - +a.amount
          : b.time.localeCompare(a.time),
    )
  const selected = id || rows?.[0]?.id
  if (!rows)
    return error ? (
      <p role="alert">
        {error} <button onClick={() => location.reload()}>Retry</button>
      </p>
    ) : (
      <p role="status">Loading risk queue…</p>
    )
  if (!selected) return <p>No eligible transfers.</p>
  return (
    <div className={'studio ' + (collapsed ? 'collapsed' : '') + (open ? ' open' : '')}>
      <aside className="queue">
        <div className="bar">
          <h2>
            Risk queue <small>{filtered?.length}</small>
          </h2>
          <button
            aria-label="Collapse queue"
            onClick={() => {
              C(true)
              O(false)
            }}
          >
            <PanelLeft />
          </button>
        </div>
        <label className="search">
          <Search />
          <input
            aria-label="Search queue"
            placeholder="Transfer, account or format"
            value={q}
            onChange={(e) => S(e.target.value)}
          />
        </label>
        <label className="bar">
          Sort by
          <select value={sort} onChange={(e) => B(e.target.value)}>
            <option value="risk">Risk ↓</option>
            <option value="amount">Amount ↓</option>
            <option value="time">Latest</option>
          </select>
        </label>
        <small>{demo ? 'Illustrative scores' : 'Calibrated estimates'} · No verdict</small>
        <div className="rows">
          {filtered?.map((e) => (
            <button
              key={e.id}
              aria-pressed={selected === e.id}
              className={selected === e.id ? 'selected' : ''}
              onClick={() => {
                setId(e.id)
                O(false)
              }}
            >
              <b>TX-{e.id}</b>
              <strong>{(e.risk * 100).toFixed(2)}%</strong>
              <span>
                {e.src} → {e.dst}
              </span>
              <small>{e.time.slice(5)}</small>
              <span>{money(e.amount)}</span>
            </button>
          ))}
          {!filtered?.length && (
            <p>
              No matching transfers. <button onClick={() => S('')}>Clear</button>
            </p>
          )}
        </div>
      </aside>
      <Context
        key={selected}
        id={selected}
        expand={() => {
          C(false)
          O(!open)
        }}
      />
    </div>
  )
}
function Context({ id, expand }: { id: number; expand: () => void }) {
  const { data: d, error } = useData<CaseDetails>('case/' + id)
  return (
    <>
      <div className="centre">
        <button className="mobile" onClick={expand}>
          <PanelLeft /> Risk queue
        </button>
        {d ? (
          <>
            <div className="bar">
              <h2>TX-{id}</h2>
              <small>
                {d.anchor.format} · {d.anchor.time} · Simulator time
              </small>
            </div>
            <div className="summary">
              {[
                ['Amount', money(d.anchor.amount)],
                ['Sender', d.anchor.src],
                ['Receiver', d.anchor.dst],
              ].map(([k, v]) => (
                <div key={k}>
                  {k}
                  <b>{v}</b>
                </div>
              ))}
            </div>
            <Network d={d} />
          </>
        ) : error ? (
          <p role="alert">
            {error}
            <button onClick={() => location.reload()}>Retry</button>
          </p>
        ) : (
          <p role="status">Loading case…</p>
        )}
      </div>
      {d && (
        <Live d={d}>
          <Drivers d={d} />
        </Live>
      )}
    </>
  )
}
function App() {
  const [page, P] = useState(route),
    [id, I] = useState(0),
    [guide, G] = useState(() => !preference('guide'))
  const home = page === 'Home',
    desk = home || page === 'Investigations'
  useEffect(() => {
    history.scrollRestoration = 'manual'
    const change = () => {
      P(route())
      document.querySelector('main')?.focus({ preventScroll: true })
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  const go = (n: number) => {
    I(n)
    navigate('Investigations')
  }
  return (
    <div className={'app ' + (home ? 'home' : '')}>
      <a
        className="skip"
        href="#content"
        onClick={(e) => {
          e.preventDefault()
          document.querySelector('main')?.focus()
        }}
      >
        Skip navigation
      </a>
      <header>
        <button aria-label="AIRIE home" onClick={() => navigate(demo ? 'Home' : 'Investigations')}>
          <Brand />
        </button>
        {home ? (
          <>
            <a href="#research">Research</a>
            <a href="#methodology">Methodology</a>
            <a href={source}>
              GitHub <ArrowUpRight />
            </a>
          </>
        ) : (
          <>
            <Navigation page={page} />
            <small>{demo ? 'Fictional demo' : 'Local engine'}</small>
          </>
        )}
        <Appearance />
      </header>
      <main tabIndex={-1} id="content">
        {home && (
          <div className="hero">
            <h1>AIRIE</h1>
            <h2>Agentic Investigation &amp; Risk Intelligence Engine</h2>
            <p>
              AIRIE combines machine learning and historical account relationships to study suspicious
              transfers. Follow the evidence behind each finding.
            </p>
            <div className="controls">
              <button className="primary" onClick={() => jump('demo')}>
                <Play /> Explore interactive demo
              </button>
              <a href="#research">View research</a>
              <a href={source}>
                View source code <ArrowUpRight />
              </a>
            </div>
          </div>
        )}
        {desk ? (
          <div className="terminal" id="demo" tabIndex={-1}>
            {home && (
              <div className="disclosure">
                <b>Recorded demo</b>
                <span>
                  Six original fictional cases, illustrative scores and recorded results in both modes.
                  Runs in your browser without bank data, live inference or API keys. Live queries,
                  retrieval and AI require the local engine.
                </span>
              </div>
            )}
            {home && (
              <div className="rail">
                <Brand />
                <Navigation page="Investigations" />
                <span>Interactive fictional demo</span>
              </div>
            )}
            {!home && demo && guide && (
              <div className="guide">
                Select a case, filter the ledger by account, then replay an objective and open its
                citations. Try Vale for conflicting rules or Maple for missing evidence. Withheld
                conclusions need review.
                <button
                  aria-label="Dismiss guide"
                  onClick={() => {
                    G(false)
                    save('guide', '1')
                  }}
                >
                  <X />
                </button>
              </div>
            )}
            <Desk id={id} setId={I} />
          </div>
        ) : page === 'Reports' ? (
          <Reports go={go} />
        ) : page === 'Evidence' ? (
          <Evidence go={go} />
        ) : page === 'System' ? (
          <System />
        ) : page === 'Research' ? (
          <Research />
        ) : (
          <Methodology />
        )}
        {home && <Showcase source={source} />}
      </main>
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
