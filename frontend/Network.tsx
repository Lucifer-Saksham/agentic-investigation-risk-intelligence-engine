import React, { useState } from 'react'
import { Landmark, ZoomIn, ZoomOut, Maximize, Minimize, X } from 'lucide-react'
import { demo, money } from './client'
import type { CaseDetails as Case, Transaction } from './types'
const account = (s: string) => s.split(':')[1]
export function Network({ d }: { d: Case }) {
  const a = d.anchor
  const [focus, setFocus] = useState(''),
    [zoom, Z] = useState(1),
    [max, M] = useState(false),
    [limit, L] = useState(5),
    [hours, H] = useState(0),
    [edge, E] = useState<Transaction>()
  const recent = d.history.filter(
    (e) =>
      !hours ||
      Date.parse(a.time.replace(' ', 'T') + 'Z') - Date.parse(e.time.replace(' ', 'T') + 'Z') <=
        hours * 36e5,
  )
  const nodes = [a.src, a.dst],
    seen = new Set(nodes)
  const xy = new Map<string, number[]>([
    [a.src, [218, 198]],
    [a.dst, [542, 198]],
  ])
  for (const [j, key] of nodes.entries()) {
    const side: string[] = []
    for (const e of recent) {
      const other = e.src === key ? e.dst : e.dst === key ? e.src : ''
      if (other && !seen.has(other) && side.length < limit) {
        side.push(other)
        seen.add(other)
      }
    }
    side.forEach((s, i) =>
      xy.set(s, [j ? 682 : 78, side.length === 1 ? 198 : 48 + (i * 290) / (side.length - 1)]),
    )
  }
  const links = recent.filter((r) => xy.has(r.src) && xy.has(r.dst))
  const filtered = [a, ...recent].filter((e) => !focus || e.src === focus || e.dst === focus)
  const pick = (s: string) => {
    setFocus(s === focus ? '' : s)
    E(undefined)
  }
  const drag = React.useRef<number[]>([])
  const canvas = React.useRef<HTMLDivElement>(null)
  const fit = () => {
    Z(1)
    canvas.current?.scrollTo(0, 0)
  }
  return (
    <>
      <section
        className={max ? 'expanded' : ''}
        onKeyDown={(e) => {
          if (e.key === 'Escape') M(false)
        }}
      >
        <div className="bar">
          <h2>Transfer network</h2>
          <div className="controls">
            <button
              aria-label="Zoom in"
              disabled={zoom >= 2}
              onClick={() => Z(Math.min(2, zoom + 0.25))}
            >
              <ZoomIn />
            </button>
            <button
              aria-label="Zoom out"
              disabled={zoom <= 0.75}
              onClick={() => Z(Math.max(0.75, zoom - 0.25))}
            >
              <ZoomOut />
            </button>
            <button aria-label="Fit network" onClick={fit}>
              <Minimize />
            </button>
            <button
              aria-label="Expand network"
              onClick={() => {
                M(!max)
                fit()
              }}
              aria-pressed={max}
            >
              {max ? <X /> : <Maximize />}
            </button>
          </div>
        </div>
        <div
          className="grid"
          ref={canvas}
          tabIndex={0}
          aria-label="Network preview. Zoom then drag or use arrow keys to pan."
          onPointerDown={(e) => {
            if ((e.target as Element).closest('.hit')) return
            const el = e.currentTarget
            el.setPointerCapture(e.pointerId)
            drag.current = [e.clientX + el.scrollLeft, e.clientY + el.scrollTop]
          }}
          onPointerMove={(e) => {
            const el = e.currentTarget
            if (el.hasPointerCapture(e.pointerId))
              el.scrollTo(drag.current[0] - e.clientX, drag.current[1] - e.clientY)
          }}
        >
          <svg
            viewBox="0 0 760 396"
            width={zoom * 100 + '%'}
            height={zoom * 100 + '%'}
            role="group"
            aria-label="Directed transfers. Select an account to filter the table."
          >
            <defs>
              {['muted', 'accent'].map((k) => (
                <marker key={k} id={k} markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">
                  <path d="M0 0L6 3L0 6Z" fill={'var(--' + k + ')'} />
                </marker>
              ))}
            </defs>
            {links.map((r) => {
              const [x, y] = xy.get(r.src)!,
                [u, v] = xy.get(r.dst)!,
                dx = u - x,
                dy = v - y,
                len = Math.hypot(dx, dy) || 1
              const k = nodes.includes(r.src) ? 37 : 23,
                l = nodes.includes(r.dst) ? 39 : 25
              const peers = links.filter(
                (t) => [t.src, t.dst].sort().join('|') === [r.src, r.dst].sort().join('|'),
              )
              const bend =
                nodes.includes(r.src) && nodes.includes(r.dst)
                  ? (peers.indexOf(r) % 2 ? -1 : 1) * (100 + peers.indexOf(r) * 8)
                  : (peers.indexOf(r) - (peers.length - 1) / 2) * 32
              const path =
                r.src === r.dst
                  ? 'M' + (x - 22) + ' ' + (y - 28) + 'c-25 -61 70 -61 44 0'
                  : 'M' +
                    (x + (dx * k) / len) +
                    ' ' +
                    (y + (dy * k) / len) +
                    ' Q' +
                    (x + u) / 2 +
                    ' ' +
                    ((y + v) / 2 + bend) +
                    ' ' +
                    (u - (dx * l) / len) +
                    ' ' +
                    (v - (dy * l) / len)
              const active = edge?.id === r.id
              return (
                <g
                  key={r.id}
                  tabIndex={0}
                  role="button"
                  aria-label={'Inspect TX-' + r.id}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      E(r)
                    }
                  }}
                  onClick={() => E(r)}
                  className="hit"
                >
                  <title>{'TX-' + r.id + ' · ' + money(r.amount)}</title>
                  <path
                    d={path}
                    fill="none"
                    stroke={active ? 'var(--accent)' : 'var(--edge)'}
                    strokeDasharray={active ? '' : '5 4'}
                    strokeWidth={active ? 3 : 2}
                    markerEnd="url(#muted)"
                  />
                  <path d={path} fill="none" stroke="transparent" strokeWidth="10" />
                </g>
              )
            })}
            <g
              className="hit"
              role="button"
              tabIndex={0}
              aria-label={'Inspect TX-' + a.id}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') E(a)
              }}
              onClick={() => E(a)}
            >
              <path d="M256 198H500" stroke="var(--accent)" strokeWidth="4" markerEnd="url(#accent)" />
              <text x="380" y="185">
                TX-{a.id}
              </text>
              <text x="380" y="222">
                {money(a.amount)}
              </text>
            </g>
            {Array.from(xy).map(([key, [x, y]]) => {
              const main = nodes.includes(key),
                color = key === a.src ? 'var(--action)' : key === a.dst ? '#00766f' : 'var(--edge)'
              return (
                <g
                  key={key}
                  className="hit"
                  tabIndex={0}
                  role="button"
                  aria-label={'Filter ' + key}
                  onClick={() => pick(key)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      pick(key)
                    }
                  }}
                  transform={'translate(' + x + ',' + y + ')'}
                >
                  <title>{key}</title>
                  <circle
                    r={main ? 34 : 21}
                    fill={main ? color : 'var(--bg)'}
                    stroke={key === focus ? 'var(--text)' : color}
                    strokeWidth={key === focus ? 6 : 2}
                  />
                  <Landmark
                    x={main ? -17 : -11}
                    y={main ? -17 : -11}
                    size={main ? 34 : 22}
                    color={main ? 'white' : color}
                  />
                  <text y={main ? 55 : 42}>
                    {account(key).length > 11
                      ? account(key).slice(0, 4) + '…' + account(key).slice(-5)
                      : account(key)}
                  </text>
                  {main && <text y="76">{key === a.src ? 'Sender' : 'Receiver'}</text>}
                </g>
              )
            })}
          </svg>
        </div>
        <div className="bar mini">
          <span>
            {links.length} of {recent.length} prior transfers drawn · dashed
          </span>
          <select
            aria-label="History interval"
            value={hours}
            onChange={(e) => {
              H(+e.target.value)
              setFocus('')
              E(undefined)
            }}
          >
            <option value="0">All preview times</option>
            <option value="24">Last 24 hours</option>
            <option value="1">Last hour</option>
          </select>
          <button
            disabled={recent.length === links.length && limit !== 3 && xy.size <= 5}
            onClick={() => L(limit === 3 ? 5 : 3)}
          >
            {limit === 3 ? 'Expand' : 'Limit'} nodes
          </button>
        </div>
      </section>
      <div className="bar">
        <h2>Transfer ledger ({filtered.length})</h2>
        {focus && (
          <button onClick={() => pick(focus)}>
            {focus} <X />
          </button>
        )}
      </div>
      {edge && (
        <aside className="note">
          <button aria-label="Close transfer" onClick={() => E(undefined)}>
            <X />
          </button>
          TX-{edge.id} · {edge.format} · {money(edge.amount)}
          <br />
          {edge.src} → {edge.dst} · {edge.time}
        </aside>
      )}
      <small>Preview · anchor (solid) and up to 20 earlier USD transfers. Time zone unspecified.</small>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Simulator time</th>
              <th>From</th>
              <th>To</th>
              <th>Amount</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr className={edge?.id === r.id ? 'selected' : ''} key={r.id}>
                <td>
                  <button onClick={() => E(r)}>{r.time}</button>
                </td>
                <td>
                  <button
                    aria-label={'Select sender ' + r.src}
                    onClick={() => pick(r.src)}
                    title={r.src}
                  >
                    {r.src}
                  </button>
                </td>
                <td>
                  <button onClick={() => pick(r.dst)} title={r.dst}>
                    {r.dst}
                  </button>
                </td>
                <td>{money(r.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!filtered.length && <p>No records for this interval.</p>}
    </>
  )
}
export function Drivers({ d }: { d: Case }) {
  const entries = Object.entries(d.score.contributions)
    .filter(([k]) => k !== 'bias')
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
  return (
    <section>
      <h2>Risk drivers</h2>
      {entries.slice(0, 6).map(([k, v]) => (
        <div className="driver" key={k}>
          <span>{k.replaceAll('_', ' ')}</span>
          <div>
            <i
              style={{
                width: Math.abs(v / (entries[0][1] || 1)) * 50 + '%',
                ...(v >= 0 ? { left: '50%' } : { right: '50%', background: 'var(--red)' }),
              }}
            />
          </div>
          <strong>
            {v >= 0 ? '+' : ''}
            {v.toFixed(2)}
          </strong>
        </div>
      ))}
      <small>
        {demo ? 'Illustrative' : 'Model'} contributions to raw margin · separate from probability.
        Association does not establish cause.
      </small>
      <details>
        <summary>Margin breakdown</summary>Bias {d.score.contributions.bias} · raw{' '}
        {d.score.margin.toFixed(5)}
        <pre>{JSON.stringify(d.score.contributions, null, 2)}</pre>
      </details>
    </section>
  )
}
