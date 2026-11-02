import { chromium } from 'playwright'
import { createServer } from 'node:http'
import { readdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { mkdirSync, readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import data from './recordings.json' with { type: 'json' }
const base = '/agentic-investigation-risk-intelligence-engine/'
const hosted = process.argv.includes('--live')
const output = process.env.AIRIE_SHOTS || tmpdir() + '/airie45/'
mkdirSync(output, { recursive: true })
// Serve only emitted files, with no SPA fallback, API or dev server.
const root = new URL('./dist-demo/', import.meta.url)
const files = new Set(readdirSync(root, { recursive: true }))
const mime = { js: 'text/javascript', css: 'text/css', html: 'text/html', svg: 'image/svg+xml' }
const server = createServer((req, res) => {
  const name = req.url === base ? 'index.html' : req.url.slice(base.length)
  const type = mime[name.split('.').pop()]
  if (!req.url.startsWith(base) || !files.has(name) || !type) {
    res.writeHead(404)
    res.end()
    return
  }
  res.writeHead(200, { 'Content-Type': type })
  res.end(readFileSync(new URL(name, root)))
})
if (!hosted) await new Promise((resolve) => server.listen(4189, '127.0.0.1', resolve))
const url = (hosted ? 'https://lucifer-saksham.github.io' : 'http://127.0.0.1:4189') + base
let browser
try {
  browser = await chromium.launch({ channel: 'chrome' })
  const p = await browser.newPage({
    viewport: { width: 1440, height: 900 },
    colorScheme: 'light',
    reducedMotion: 'reduce',
  })
  p.setDefaultTimeout(hosted ? 20000 : 5000)
  const errors = [],
    requests = new Set()
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (m) => {
    if (['error', 'warning'].includes(m.type())) errors.push(m.text())
  })
  p.on('response', (r) => {
    if (!r.ok() && r.status() !== 304) errors.push(r.url())
  })
  await p.route('**/*', (r) => {
    const u = r.request().url()
    requests.add(u)
    if (u.startsWith(url) && !u.includes('/api/')) return r.continue()
    errors.push(u.slice(0, 120))
    return r.abort()
  })
  const el = (s) => p.locator(s),
    button = (name) => p.getByRole('button', { name, exact: true })
  const theme = (mode) => p.getByLabel('Appearance').selectOption(mode)
  const ready = () => el('.grid svg').first().waitFor()
  const shot = async (name) => {
    await p.waitForTimeout(80)
    assert.equal(await p.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, name)
    await p.screenshot({ path: output + name + '.png', fullPage: name.includes('mobile-full') })
  }
  const start = performance.now()
  await p.goto(url)
  await ready()
  assert.equal(await p.getByLabel('Appearance').inputValue(), 'system')
  console.log('Landing through network ready ms', Math.round(performance.now() - start))
  assert.match(await p.title(), /AIRIE/)
  assert.equal(await el('vite-error-overlay').count(), 0)
  await p.emulateMedia({ colorScheme: 'dark' })
  await p.waitForSelector('html[data-theme=dark]')
  const switched = performance.now()
  await theme('light')
  await p.waitForSelector('html[data-theme=light]')
  console.log('Appearance ms', Math.round(performance.now() - switched))
  await p.reload()
  await ready()
  assert.equal(await el('html').getAttribute('data-theme'), 'light')
  await shot('first')
  await button('Explore interactive demo').click()
  assert.equal(await p.evaluate(() => document.activeElement.id), 'demo')
  await p.getByLabel('Objective').selectOption('mutual')
  await button('Replay investigation').click()
  await el('.report h3.verified').waitFor()
  await el('.fact button').first().click()
  await el('.report .note').waitFor()
  await el('.rows button').nth(1).click()
  await el('.centre h2').first().filter({ hasText: '81000201' }).waitFor()
  assert.equal(await el('.report').count(), 0)
  await el('.rows button').first().click()
  await el('footer a').first().click()
  await button('Dismiss guide').click()
  await shot('desk')
  const search = p.getByLabel('Search queue')
  await search.fill('Orion')
  assert.equal(await el('.rows button').count(), 1)
  await search.fill('none')
  await button('Clear').click()
  await p.getByLabel('Sort by').selectOption('amount')
  assert.match(await el('.rows button').first().innerText(), /Mist/)
  await p.getByLabel('Sort by').selectOption('risk')
  await button('Collapse queue').click()
  await button('Risk queue').click()
  await button('Limit nodes').click()
  await p.getByText(/8 of 10/).waitFor()
  await button('Expand nodes').click()
  await button('Filter N:Orion').focus()
  await p.keyboard.press('Tab')
  await p.keyboard.press('Shift+Tab')
  assert.ok(await button('Filter N:Orion').evaluate((e) => e === document.activeElement))
  assert.equal(await p.evaluate(() => getComputedStyle(document.activeElement).outlineStyle), 'solid')
  await p.keyboard.press('Enter')
  await p.getByText('Transfer ledger (7)').waitFor()
  await shot('entity')
  await button('Filter N:Orion').click()
  await button('Inspect TX-81000102').press('Enter')
  await el('.centre .note').waitFor()
  await button('Zoom in').click()
  await button('Zoom in').click()
  await el('.grid').focus()
  await p.keyboard.press('ArrowRight')
  await p.waitForTimeout(250)
  assert.ok((await el('.grid').evaluate((e) => e.scrollLeft)) > 0)
  await button('Fit network').click()
  await button('Expand network').click()
  await p.keyboard.press('Escape')
  await p.getByLabel('History interval').selectOption('1')
  assert.equal(await el('tbody tr').count(), 2)
  await p.getByLabel('History interval').selectOption('0')
  for (const [index, c] of Object.values(data.cases).entries()) {
    await el('.rows button').nth(index).click()
    await el('.centre h2')
      .first()
      .filter({ hasText: String(c.anchor.id) })
      .waitFor()
    assert.equal(await el('.report').count(), 0)
    for (const r of data.reports.filter((r) => r.edge === c.anchor.id)) {
      await p.getByLabel('Investigation mode').selectOption(r.mode)
      await p.getByLabel('Objective').selectOption(r.objective)
      await button('Replay investigation').click()
      await el('.report h3.' + r.verification_status).waitFor()
      assert.ok((await el('.report').innerText()).includes(r.verification_status))
      for (const citation of await el('.fact button').all()) {
        await citation.click()
        const note = await el('.report .note').innerText()
        assert.ok(note.includes(await citation.innerText()) && !note.includes('unavailable'))
      }
      if (index < 3 && r.objective === 'threshold') {
        await el('.panel').evaluate((e) => (e.scrollTop = 0))
        await shot('threshold-' + index + '-' + r.mode)
        await theme('dark')
        await shot('dark-result-' + index + '-' + r.mode)
        await theme('light')
      }
    }
  }
  await button('Evidence').click()
  await p.getByLabel('Search policies').fill('Vale')
  await button('Search').click()
  await p.waitForFunction(() => document.querySelectorAll('article section').length === 2)
  await button('Receipts').click()
  await p.getByLabel('Filter evidence').fill('Orion')
  await el('article summary').first().click()
  await el('article details[open] pre').filter({ hasText: 'query_digest' }).waitFor()
  await button('Transactions').click()
  await p.getByLabel('Filter evidence').fill('Maple')
  await el('article summary').first().click()
  await button('Open case').first().click()
  await el('.summary').filter({ hasText: 'Maple' }).waitFor()
  await button('Reports').click()
  await el('.report').first().waitFor()
  const download = p.waitForEvent('download')
  await p.getByText('Export locally').first().click()
  assert.deepEqual(JSON.parse(readFileSync(await (await download).path())), data.reports[0])
  const research = performance.now()
  await button('Research').click()
  await el('.plot').waitFor()
  console.log('Research table ms', Math.round(performance.now() - research))
  await button('Daily recall').click()
  await p.getByText('0.278798').waitFor()
  for (const [width, height] of [
    [1920, 1080],
    [1440, 900],
    [1280, 800],
    [768, 1024],
    [390, 844],
    [375, 812],
    [844, 390],
  ]) {
    await p.setViewportSize({ width, height })
    for (const mode of ['light', 'dark']) {
      await theme(mode)
      for (const page of [
        'home',
        'investigations',
        ...([1440, 390].includes(width) ? ['evidence', 'reports', 'research', 'methodology'] : []),
      ]) {
        await p.goto(url + '#' + page)
        await p.reload()
        if (['home', 'investigations'].includes(page)) await ready()
        else await el('h1').first().waitFor()
        if (page === 'reports') await el('.report').first().waitFor()
        await p.evaluate(() => scrollTo(0, 0))
        await shot(page + '-' + width + '-' + mode)
        if (page === 'home') {
          await p.screenshot({ path: output + 'landing-' + width + '-' + mode + '.png', fullPage: true })
          assert.ok(
            await el('.centre,.panel').evaluateAll((els) =>
              els.every((e) => e.scrollHeight <= e.clientHeight + 1),
            ),
          )
          await button('Limitations').click()
          assert.equal(await p.evaluate(() => document.activeElement.id), 'limits')
        }
        if (width === 390 && page === 'investigations') {
          await shot('mobile-full-' + mode)
          await button('Risk queue').click()
          await el('.rows button').nth(1).click()
          await p.getByLabel('Objective').selectOption('threshold')
          await button('Replay investigation').click()
          await el('.report .withheld').waitFor()
        }
      }
    }
  }
  await p.setViewportSize({ width: 1672, height: 941 })
  await p.goto(url)
  await ready()
  await shot('concept-size')
  assert.deepEqual(errors, [])
  const failed = await browser.newPage()
  await failed.route('**/assets/recordings-*.js', (route) => route.abort())
  await failed.goto(url)
  await failed.getByRole('alert').waitFor({ timeout: 5000 })
  await failed.unrouteAll()
  await failed.getByRole('button', { name: 'Retry' }).click()
  await failed.locator('.grid').waitFor({ timeout: 5000 })
  console.log('Requests', [...requests].sort())
  console.log('PASS', browser.version(), requests.size, 'same-subpath URLs', output)
} finally {
  if (!hosted) {
    server.closeAllConnections()
    server.close()
  }
  for (const context of browser?.contexts() ?? []) await context.close()
  await browser?.close()
}
