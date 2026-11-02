import { ArrowRight } from 'lucide-react'
const flow = [
  ['Synthetic transfers', 'Start with timestamped payments in IBM HI-Small.'],
  ['Historical features', 'Count earlier payments, distinct partners and reverse transfers.'],
  ['Risk scoring', 'Graph-enhanced LightGBM ranks transfers using these features.'],
  ['Review queue', 'Prioritise eligible transfers by calibrated score.'],
  ['Evidence and tools', 'Retrieve policies and query the ledger for exact amounts.'],
  ['Investigation', 'Follow a fixed procedure or let Qwen select allowed tools.'],
  ['Verification', 'Check each claim and its citations against the evidence.'],
  ['Decision', 'Show supported findings and withhold unresolved conclusions.'],
]
const stack = [
  ['Data engineering', 'Python, SQL, DuckDB, Parquet'],
  ['Machine learning', 'LightGBM, scikit-learn, historical graph features'],
  [
    'AI and retrieval',
    'Qwen 7B, llama.cpp, BGE embeddings, SQLite FTS5, reciprocal rank fusion and deterministic verification',
  ],
  ['Application', 'FastAPI, React, TypeScript, Vite'],
  ['Testing and delivery', 'Playwright, GitHub Actions, GitHub Pages'],
]
function Comparison({ title, rows }: { title: string; rows: [string, number, string][] }) {
  return (
    <figure>
      <figcaption>{title}</figcaption>
      {rows.map(([label, value, display]) => (
        <div className="measure" key={label}>
          <span>{label}</span>
          <b>{display}</b>
          <div aria-hidden="true">
            <i style={{ width: value * 100 + '%' }} />
          </div>
        </div>
      ))}
    </figure>
  )
}
export function jump(id: string) {
  const target = document.getElementById(id)
  target?.focus({ preventScroll: true })
  target?.scrollIntoView({
    block: 'start',
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })
}
export function Showcase({ source }: { source: string }) {
  return (
    <div className="story">
      <section>
        <h2>What can one transfer tell us?</h2>
        <p>
          A payment can look ordinary in isolation. Has money moved in both directions before? Did
          earlier payments exceed a review threshold? A risk score can help decide where to look.
          Answering those questions takes transaction records, exact calculations and the applicable
          policy.
        </p>
        <p>
          Try Orion’s reciprocal transfers, then compare Vale’s outflows against its two conflicting
          rules. Open a citation to see why a conclusion was withheld.
        </p>
        <a href="#investigations">
          Open full workspace <ArrowRight />
        </a>
      </section>
      <section>
        <h2>From payment to finding</h2>
        <p>
          The local engine separates prediction from verification. The graph shows a preview. Historical
          calculations cover all eligible earlier transfers.
        </p>
        <ol className="flow">
          {flow.map(([title, text]) => (
            <li key={title}>
              <b>{title}</b>
              {text}
            </li>
          ))}
        </ol>
        <div className="pair">
          <div>
            <h3>Deterministic · recommended</h3>Each objective follows a fixed sequence of analytical
            tools. AIRIE checks exact results against transaction, policy or receipt references.
          </div>
          <div>
            <h3>AI-assisted · experimental</h3>Local Qwen 7B chooses among predefined tools and uses
            retrieved evidence. The same checks apply. It completed fewer benchmark cases than the
            deterministic workflow.
          </div>
        </div>
      </section>
      <section>
        <h2>Research findings</h2>
        <p>
          Researchers evaluated five approaches on 5,078,345 synthetic transactions. The forward test
          contained 1,015,564 transfers. A separate investigation benchmark used 60 fictional cases,
          including five invalid requests that AIRIE rejected.
        </p>
        <div className="pair">
          <Comparison
            title="Average precision · 0 to 1"
            rows={[
              ['Tabular LightGBM', 0.258477, '0.258477'],
              ['Graph-enhanced LightGBM', 0.413843, '0.413843'],
            ]}
          />
          <Comparison
            title="Strict completion · 0 to 100%"
            rows={[
              ['Deterministic', 1, '55/55 · 100%'],
              ['AI-assisted', 49 / 55, '49/55 · 89.09%'],
            ]}
          />
        </div>
        <p>
          Graph features raised average precision by 60.1% relative to tabular LightGBM. This measures
          ranking quality, not classification accuracy. At a daily alert budget of 0.5%, recall rose from
          21.26% to 27.88%.
        </p>
        <div id="limits" tabIndex={-1}>
          <h3>Limits of the evidence</h3>
          <p>
            The sparse final period contributed 655 positives in just 1,108 transfers, lifting pooled
            average precision. Recall fell when unseen accounts were ranked within their cohort. AIRIE
            has no validation in real banking operations. Scores cannot establish financial crime.
          </p>
          <p>
            Historical hybrid retrieval reached 79.67% Recall@10 against an 85% target. Experimental AI
            missed its 90% completion target. Strict completion can include correctly withholding an
            answer. A correct citation can still leave required evidence missing.
          </p>
        </div>
        <a href="#research">
          Compare all results <ArrowRight />
        </a>
      </section>
      <section>
        <h2>Technology by responsibility</h2>
        <dl>
          {stack.map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      </section>
      <footer>
        <a href="#investigations">Investigations</a>
        <a href="#evidence">Evidence Explorer</a>
        <a href="#reports">Reports</a>
        <a href="#research">Research</a>
        <a href="#methodology">Methodology</a>
        <button onClick={() => jump('limits')}>Limitations</button>
        <a href={source}>GitHub</a>
      </footer>
    </div>
  )
}
