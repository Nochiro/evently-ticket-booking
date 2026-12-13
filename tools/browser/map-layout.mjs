import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from 'playwright'

// H02 T89: read-only rendered regression for orientation during horizontal map scrolling.
const root = resolve(import.meta.dirname, '../..'), base = 'http://localhost:5173'
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
const auth = await fetch(base + '/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: credentials.customerEmail, password: credentials.customerPassword }) })
assert.equal(auth.status, 200)
const { access_token: token } = await auth.json()
const response = await fetch(base + '/api/events', { headers: { Authorization: `Bearer ${token}` } })
assert.equal(response.status, 200)
const event = (await response.json()).find(event => event.event_code === 'DEMO5B-STORIES')
assert.ok(event)
const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 1000 }, reducedMotion: 'reduce' })
  await page.goto(`${base}/login?next=${encodeURIComponent(`/events/${event.id}`)}`)
  await page.getByLabel('Email address').fill(credentials.customerEmail)
  await page.getByLabel('Password', { exact: true }).fill(credentials.customerPassword)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByRole('button', { name: 'Seat E8, booked', exact: true }).waitFor()
  const geometry = await page.evaluate(() => {
    const map = document.querySelector('.seat-map')
    map.scrollLeft = 180
    const bounds = map.getBoundingClientRect()
    const stage = document.querySelector('.seat-stage').getBoundingClientRect()
    const row = document.querySelector('.seat-row-label').getBoundingClientRect()
    return { scroll: map.scrollLeft, mapLeft: bounds.left, mapRight: bounds.right, stageLeft: stage.left, stageRight: stage.right, rowLeft: row.left }
  })
  assert.ok(geometry.scroll > 0, 'Wide venue must actually scroll')
  assert.ok(geometry.stageLeft >= geometry.mapLeft && geometry.stageRight <= geometry.mapRight, 'Full stage orientation must remain visible when the map scrolls')
  assert.ok(geometry.rowLeft >= geometry.mapLeft, 'Row identity must remain visible when the map scrolls')
  console.log('PASS layout: mobile horizontal scrolling retains the stage orientation and row identities')
} catch (error) {
  console.error(`FAIL mobile map layout: ${error.name}; sensitive request details withheld`)
  process.exitCode = 1
} finally { await browser.close() }
