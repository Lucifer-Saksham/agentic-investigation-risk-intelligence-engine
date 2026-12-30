import test from 'node:test'
import assert from 'node:assert/strict'
import data from './recordings.json' with { type: 'json' }
import { createDemo } from './demo.mjs'
import { resolveCitation } from './runtime.mjs'
const { request, fixture } = createDemo(data)
test('recorded adapter rejects writes and unknown cases', async () => {
  assert.equal(fixture.capabilities.liveInference, false)
  await assert.rejects(request('review/example', {}))
  await assert.rejects(request('case/unknown'))
  for (const field of ['amount', 'time', 'src']) {
    const bad = structuredClone(data)
    Object.values(bad.cases)[0].history[0][field] = ''
    assert.throws(() => createDemo(bad))
  }
})
test('independent ledger oracle, scope and exact citations', async () => {
  assert.equal(data.reports.length, 84)
  for (const r of data.reports) {
    const { history, anchor: a } = data.cases[r.edge]
    const out = history.filter((t) => t.src === a.src),
      inc = history.filter((t) => t.dst === a.src)
    const total = (rows) => String(rows.reduce((n, t) => n + Number(t.amount.replace('.', '')), 0))
    const rules = r.evidence.filter((t) => t.text).map((p) => p.text.match(/= (\d+)/)[1])
    const expected = {
      amount: { amount: total([a]) },
      credited_account: { receiver: a.dst },
      count: { metric: String(out.length) },
      outgoing: { metric: total(out) },
      incoming: { metric: total(inc) },
      mutual: {
        relationship:
          out.some((t) => t.dst === a.dst) && inc.some((t) => t.src === a.dst) ? 'yes' : 'no',
      },
      threshold:
        rules.length === 2
          ? { conflict: 'unresolved' }
          : rules.length
            ? {
                metric: total(out),
                threshold: rules[0],
                exceeds: +total(out) > +rules[0] ? 'yes' : 'no',
              }
            : { metric: total(out) },
    }[r.objective]
    const slots = r.result.response.slots
    assert.deepEqual(
      Object.fromEntries(Object.entries(slots).map(([k, v]) => [k, String(v.value)])),
      expected,
      r.job,
    )
    for (const t of [a, ...history])
      assert.deepEqual(
        r.evidence.find((e) => e.id === t.id),
        t,
      )
    for (const slot of Object.values(slots)) {
      assert.ok(slot.citations.length)
      for (const id of slot.citations) {
        const c = resolveCitation(id, r.evidence, r.policy)
        if (c.kind === 'aggregate') {
          assert.equal(c.item.as_of, a.time.replace(' ', 'T') + ':00')
          assert.equal(c.item.account, a.src)
          assert.equal(
            c.item.row_count,
            r.objective === 'incoming'
              ? inc.length
              : r.objective === 'mutual'
                ? inc.filter((t) => t.src === a.dst).length + out.filter((t) => t.dst === a.dst).length
                : out.length,
          )
        } else if (c.kind === 'policy') assert.deepEqual(data.docs[id], c.item)
        else assert.equal(id, 'TX-' + a.id)
      }
    }
    const start = await request('run/' + a.id, r)
    assert.equal((await request('job/' + start.job)).report, r)
  }
})
