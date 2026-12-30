import { useData } from './data'
import type { ResearchResponse } from './types'
const pct = (v: number) => (v == null ? '—' : (v * 100).toFixed(2) + '%')
export function Archive() {
  const { data, error } = useData<ResearchResponse>('research')
  return (
    <article>
      <h1>Research laboratory</h1>
      <p>Sealed evaluation · synthetic transactions · results frozen</p>
      {!data ? (
        <p role="status">{error || 'Loading research…'}</p>
      ) : (
        <>
          <section>
            <h2>Historical models</h2>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Forward AP</th>
                    <th>ROC AUC</th>
                    <th>Recall at daily 0.5%</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.values(data.scores).map((m) => (
                    <tr key={m.model}>
                      <td>{m.model}</td>
                      <td>{m.cohorts.all.ap.toFixed(4)}</td>
                      <td>{m.cohorts.all.auc.toFixed(4)}</td>
                      <td>{pct(m.cohorts.all.budgets['50'].recall)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Graph gains are concentrated among known accounts. The sparse end period strongly affects
              pooled averages.
            </p>
          </section>
          <section>
            <h2>Sealed agent cases · {data.cases.length}</h2>
            {data.cases.map((c) => (
              <details key={c.id}>
                <summary>
                  {c.id} · {c.disposition} · {c.seconds.toFixed(2)} s
                </summary>
                <pre>{JSON.stringify(c, null, 2)}</pre>
              </details>
            ))}
          </section>
        </>
      )}
    </article>
  )
}
import { useState } from 'react'
import { demo } from './client'
const models = [
  'Frequency baseline',
  'Isolation Forest',
  'Logistic regression',
  'Tabular LightGBM',
  'Graph-enhanced LightGBM',
]
const metrics = [
  { name: 'Average precision', values: [0.00143, 0.002995, 0.116591, 0.258477, 0.413843] },
  { name: 'Daily recall', values: [0.006121, 0.008347, 0.159154, 0.212577, 0.278798] },
  { name: 'Daily precision', values: [0.002164, 0.00295, 0.056255, 0.075138, 0.098544] },
  { name: 'Brier score', values: [0.001767, 0.001766, 0.001662, 0.001547, 0.001292] },
]
export function Research() {
  const [metric, set] = useState(0)
  const { name, values } = metrics[metric]
  const ceiling = [0.5, 0.3, 0.1, 0.002][metric]
  return (
    <article>
      <h1>Research findings</h1>
      <p>Frozen evaluation · synthetic AML transfers. No real banking validation.</p>
      <section>
        <h2>Predictive models</h2>
        <p>
          Forward test · 8–18 September 2022 · 1,015,564 transfers, 1,797 positives. Average precision
          weights precision by each increase in recall. Daily capacity selects the highest-ranked 0.5%
          each day, rounded up.
        </p>
        <div className="chips">
          {metrics.map((m, i) => (
            <button key={i} aria-pressed={metric === i} onClick={() => set(i)}>
              {m.name}
            </button>
          ))}
        </div>
        <table className="plot">
          <thead>
            <tr>
              <th>Approach</th>
              <th>0 — {ceiling}</th>
              <th>{name}</th>
            </tr>
          </thead>
          <tbody>
            {models.map((m, i) => (
              <tr key={m}>
                <td>{m}</td>
                <td>
                  <i style={{ width: (values[i] / ceiling) * 100 + '%' }} />
                </td>
                <td>{values[i].toFixed(6)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          Graph features added 0.155366 AP (+60.1% relative). Daily recall rose from 21.26% to 27.88%.
          Paired 24-hour block resampling gave a descriptive 95% AP gain range of 0.08874–0.19058. Three
          of eleven blocks held 99% of rows.
        </p>
        <p>
          Lower Brier scores indicate smaller squared probability errors. The historical frequency
          baseline’s negative sigmoid slope reversed its probability ranking. AP uses raw scores.
        </p>
        <div className="note">
          <b>Sparse final period · 655 positives in 1,108 transfers</b>
          <p>
            This tail contributes 36.45% of positives and inflates pooled AP. Through September 10,
            tabular and graph AP were 0.161220 and 0.258870.
          </p>
          For 70 positives among 2,119 transfers involving unseen accounts, reranking within the cohort
          lowered recall from 20.00% to 18.57%. Filtering the global queue after selection raised cohort
          recall from 21.43% to 24.29%.
        </div>
      </section>
      <section>
        <h2>Retrieval · historical replay</h2>
        <p>
          Hybrid Recall@10 was 89.54% on 78 eligible development queries. On 172 eligible sealed queries,
          keyword reached 75.47%, semantic 67.97% and hybrid 79.67%, below the 85% target. Recall
          measures the share of relevant supplemental records in the first ten results.
        </p>
        <p>
          The identifier-first candidate tied the original methods on 23 fresh development policy probes.
          The original hybrid stayed. All methods reached 100% on 57 eligible fresh policy probes. Small
          corpora and explicit identifiers limited difficulty.
        </p>
      </section>
      <section>
        <h2>Investigation · historical replay</h2>
        <p>
          Deterministic completion was 95% and adaptive AI completion 66.5% across 200 historical cases.
          Separate pilots completed 6/100 (Qwen 1.5B) and 7/100 (7B).
        </p>
      </section>
      <section>
        <h2>Fresh evaluation · 60 fictional cases</h2>
        <p>
          Five invalid requests rejected. Strict completion on 55 supported requests includes correct
          withholding for five missing policies and five disputes, alongside 45 answerable cases.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Measure</th>
                <th>Migration</th>
                <th>Final</th>
              </tr>
            </thead>
            <tbody>
              {[
                ['Deterministic strict', '50/55 · 90.91%', '55/55 · 100%'],
                ['AI strict', '28/55 · 50.91%', '49/55 · 89.09%'],
                ['AI required facts', '62/85', '84/85'],
                ['AI correct citations', '68/73', '103/104'],
                ['AI warm median', '2.406 s', '1.179 s'],
                ['AI tool calls', '163', '80'],
              ].map((row) => (
                <tr key={row[0]}>
                  {row.map((v) => (
                    <td key={v}>{v}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="withheld">
          Experimental AI missed the 90% target. All six failures were withheld, including one mishandled
          conflict. No verified answer failed independent scoring in this evaluation. Shared templates
          and runtime order limit generalisation.
        </p>
        <a href="#methodology">Read methodology</a>
      </section>
      {!demo && <Archive />}
    </article>
  )
}
export function Methodology() {
  return (
    <article>
      <h1>Methodology</h1>
      <p>
        How can an investigator check a ranked transfer without relying on model-generated arithmetic?
      </p>
      <section>
        <h2>01　Rank synthetic transfers</h2>
        <div className="note">IBM HI-Small → temporal features → LightGBM → calibrated queue</div>
        <p>
          5,078,345 simulated transfers were split at complete minutes near 60%, 70% and 80% for
          training, validation, calibration and forward testing. Counts and currency-specific volumes use
          earlier activity only. Five graph features capture directed pair history, reverse count,
          distinct in/out degree and pair share. No graph neural network is involved.
        </p>
        <p>
          Validation AP selected the tree configuration. A separate sigmoid maps raw margins to
          probabilities. Contributions explain a score, never guilt. The local queue shows 250 eligible
          USD transfers on September 9, distinct from the daily research budget.
        </p>
      </section>
      <section>
        <h2>02　Investigate a defined objective</h2>
        <div className="note">
          Selected transfer → scoped tools → receipt or policy → verifier → report
        </div>
        <p>
          Inspect a payment or its credited account, count sender payments, total incoming or outgoing
          flows, check reciprocity or compare outflows against a fictional rule. DuckDB checks every
          eligible earlier USD row, excluding ties. Incoming uses received cents and outgoing uses paid
          cents. Equality does not exceed the threshold. The graph previews up to 20 earlier transfers.
        </p>
        <p>
          Local search fuses SQLite keyword and BGE embedding ranks. Retrieval can miss rows, so exact
          calculations use the ledger. Deterministic tools are recommended. Experimental Qwen 7B selects
          bounded actions and a disposition. The verifier replays tools and checks claims and references.
          Incomplete conclusions stay withheld without silent fallback.
        </p>
      </section>
      <section>
        <h2>03　Reproduce and interpret</h2>
        <p>
          Historical replay checked locked inputs, chronological joins and paired outputs. A separate
          frozen fictional evaluation checked evidence with independent keys and a SQLite oracle. Short
          horizons and shared templates limit transfer to other populations.
        </p>
        <p>
          The public demo replays original fictional ledgers with illustrative scores and recorded tool
          results. Live predictions, BGE retrieval, Qwen inference and saved reviews require the private
          local installation.
        </p>
        <a href="#research">Review research findings</a>
      </section>
    </article>
  )
}
