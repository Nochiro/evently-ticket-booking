import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'

// Run against the isolated evently-reserved Compose project after prepare-demo.
// Two browser processes model two independently focused customer sessions.
const root = fileURLToPath(new URL('../../', import.meta.url))
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
const secondPath = resolve(root, '.verification/reserved-second-customer.json')
const second = existsSync(secondPath) ? JSON.parse(await readFile(secondPath, 'utf8')) : { email: 'ravi-reserved@example.com', password: randomBytes(24).toString('hex') }
if (!existsSync(secondPath)) await writeFile(secondPath, JSON.stringify(second))
const base = 'http://localhost:5173', shots = resolve(root, process.env.EVENTLY_SCREENSHOT_DIRECTORY ?? 'screenshots/phase-5b')
await mkdir(shots, { recursive: true })
async function api(path, token, method = 'GET', body) {
  const response = await fetch(base + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) })
  return { status: response.status, data: response.status === 204 ? null : await response.json() }
}
async function loginToken(email, password) {
  const response = await api('/api/auth/login', null, 'POST', { email, password })
  assert.equal(response.status, 200)
  return response.data.access_token
}
const registered = await api('/api/auth/register', null, 'POST', { name: 'Ravi', ...second })
assert.ok([201, 409].includes(registered.status))
const [adminToken, firstToken, secondToken] = await Promise.all([
  loginToken(credentials.adminEmail, credentials.adminPassword),
  loginToken(credentials.customerEmail, credentials.customerPassword), loginToken(second.email, second.password),
])
const browsers = [], exceptions = []
async function page() {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  browsers.push(browser)
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' })
  const page = await context.newPage()
  page.on('pageerror', error => exceptions.push(error.name))
  return page
}
async function signIn(page, email, password, next) {
  const signOut = page.getByRole('button', { name: 'Sign out', exact: true })
  if (await signOut.isVisible()) {
    await signOut.click()
    await page.getByLabel('Email address').waitFor()
  }
  await page.goto(`${base}/login?next=${encodeURIComponent(next)}`)
  await page.getByLabel('Email address').fill(email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
}
const seat = (page, label) => page.getByRole('button', { name: new RegExp(`^Seat ${label},`) })
async function shot(page, name) { await page.screenshot({ path: resolve(shots, `${name}.png`), fullPage: true }) }
async function noOverflow(page) { assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true) }
async function map(token, eventId) { const response = await api(`/api/events/${eventId}/seats`, token); assert.equal(response.status, 200); return response.data }
async function cancel(page, bookingId) {
  await page.getByRole('link', { name: 'View My Bookings', exact: true }).click()
  const row = page.getByRole('article', { name: `Booking ${bookingId}`, exact: true })
  await row.getByRole('button', { name: `Cancel booking ${bookingId}`, exact: true }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Cancel booking', exact: true }).click()
  await row.getByText('Cancelled', { exact: true }).waitFor()
}
let step = 'administrator layout creation', createdEventId = null
try {
  const first = await page()
  await signIn(first, credentials.adminEmail, credentials.adminPassword, '/admin/new')
  await first.getByLabel('Booking mode').waitFor()
  const code = `RESERVED-${Date.now()}`
  await first.getByLabel('Event code', { exact: true }).fill(code)
  await first.getByLabel('Event name', { exact: true }).fill('A seat for a good evening')
  await first.getByLabel('Venue', { exact: true }).fill('Paper Hall, Bengaluru')
  await first.getByLabel('Category', { exact: true }).fill('Theatre')
  await first.getByLabel('Description (optional)').fill('An original fictional Evently evening. Choose a numbered place, settle in, and enjoy the programme. Created through the live administrator interface for the two-customer concurrency demonstration.')
  await first.getByLabel('Event date & time (IST)').fill(new Date(Date.now() + 3 * 86400000 + 19800000).toISOString().slice(0, 16))
  await first.getByLabel('Ticket price (INR)').fill('90.25')
  await first.getByLabel('Booking mode').selectOption('reserved')
  await first.getByLabel('Rows', { exact: true }).fill('5')
  await first.getByLabel('Seats per row', { exact: true }).fill('8')
  await shot(first, 'administrator-layout-1440')
  await first.getByRole('button', { name: 'Create event', exact: true }).click()
  await first.getByRole('status').filter({ hasText: 'Event created.' }).waitFor()
  const original = (await api('/api/events?scope=all', adminToken)).data.find(event => event.event_code === code)
  assert.equal(original.total_capacity, 40)
  createdEventId = original.id
  assert.equal(original.seating_mode, 'reserved')
  await writeFile(resolve(root, '.verification/reserved-demo-event.json'), JSON.stringify({ id: original.id, code }))
  console.log('PASS 1: real administrator creates a 5 × 8 numbered layout; 40 persisted seats')

  step = 'independent customers select the same seat'
  const other = await page()
  await signIn(first, credentials.customerEmail, credentials.customerPassword, `/events/${original.id}`)
  await signIn(other, second.email, second.password, `/events/${original.id}`)
  await seat(first, 'A3').waitFor()
  await seat(other, 'A3').waitFor()
  for (const width of [320, 390, 768, 1440]) { await first.setViewportSize({ width, height: 1000 }); await noOverflow(first) }
  await seat(first, 'A3').focus(); await first.keyboard.press('Space')
  await seat(other, 'A3').click()
  assert.equal(await seat(first, 'A3').getAttribute('aria-pressed'), 'true')
  assert.equal(await seat(other, 'A3').getAttribute('aria-pressed'), 'true')
  await shot(first, 'selected-desktop-1440')
  await other.setViewportSize({ width: 390, height: 844 })
  await shot(other, 'selected-mobile-390')
  assert.equal((await map(adminToken, original.id)).filter(seat => !seat.available).length, 0)
  console.log('PASS 2: two distinct authenticated customers in separate browser processes select A3; selection makes no reservation')

  step = 'first succeeds and second receives a real conflict'
  await first.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await first.getByRole('heading', { name: "You're going." }).waitFor()
  await first.getByText('A3', { exact: true }).waitFor()
  const firstBooking = await first.locator('.receipt-reference code').innerText()
  await shot(first, 'confirmed-A3-1440')
  await other.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await other.getByText('No longer available: A3. Choose alternatives.').waitFor()
  assert.equal(await seat(other, 'A3').isDisabled(), true)
  assert.equal((await api('/api/bookings/me', secondToken)).data.filter(booking => booking.event_id === original.id).length, 0)
  assert.equal((await map(adminToken, original.id)).filter(seat => !seat.available).length, 1)
  await noOverflow(other)
  await shot(other, 'conflict-A3-mobile-390')
  console.log('PASS 3: A3 commits once; second browser receives real 409 and identifies A3; exactly one occupied seat and no losing booking')

  step = 'alternative selection and exact owner restoration'
  await seat(other, 'A4').click()
  await other.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await other.getByRole('heading', { name: "You're going." }).waitFor()
  await other.getByText('A4', { exact: true }).waitFor()
  const secondBooking = await other.locator('.receipt-reference code').innerText()
  await shot(other, 'recovered-A4-mobile-390')
  assert.equal((await api(`/api/events/${original.id}`, adminToken)).data.available_seats, 38)
  await cancel(first, firstBooking)
  const afterCancel = await map(adminToken, original.id)
  assert.equal(afterCancel.find(seat => seat.label === 'A3').available, true)
  assert.equal(afterCancel.find(seat => seat.label === 'A4').available, false)
  assert.equal((await api(`/api/bookings/${firstBooking}/cancel`, firstToken, 'POST')).status, 409)
  assert.equal((await map(adminToken, original.id)).find(seat => seat.label === 'A4').available, false)
  await cancel(other, secondBooking)
  assert.equal((await api(`/api/events/${original.id}`, adminToken)).data.available_seats, 40)
  await other.getByRole('article', { name: `Booking ${secondBooking}`, exact: true }).getByText('Seats A4', { exact: true }).waitFor()
  await shot(other, 'retained-seats-history-390')
  console.log('PASS 4: second customer deliberately books A4; exact owner cancellation releases A3 alone; repeat cancellation cannot release A4; history keeps both identities')

  step = 'focus refresh and uncertain committed selected-seat booking'
  // New navigation uses an actual DOM link; the tab-memory session stays intact.
  await other.locator(`a[href="/events/${original.id}"]`).first().click()
  await seat(other, 'A5').waitFor()
  await seat(other, 'A5').click()
  const before = (await api('/api/bookings/me', secondToken)).data
  let attempts = 0
  await other.route(`**/api/events/${original.id}/book`, async route => {
    attempts++
    assert.equal((await route.fetch()).status(), 201)
    await route.abort('failed')
  })
  await other.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await other.getByText('Your booking outcome is uncertain. Check My Bookings before trying again.').waitFor()
  assert.equal(await other.getByRole('button', { name: 'Book 1 ticket', exact: true }).isDisabled(), true)
  const recovered = (await api('/api/bookings/me', secondToken)).data.filter(item => !before.some(old => old.id === item.id))
  assert.equal(recovered.length, 1)
  assert.deepEqual(recovered[0].seats.map(seat => seat.label), ['A5'])
  assert.equal(attempts, 1)
  await other.unroute(`**/api/events/${original.id}/book`)
  await other.getByRole('link', { name: 'Check My Bookings', exact: true }).click()
  const row = other.getByRole('article', { name: `Booking ${recovered[0].id}`, exact: true })
  await row.getByRole('button', { name: `Cancel booking ${recovered[0].id}`, exact: true }).click()
  await other.getByRole('dialog').getByRole('button', { name: 'Cancel booking', exact: true }).click()
  await row.getByText('Cancelled', { exact: true }).waitFor()
  assert.equal(attempts, 1)
  assert.equal((await map(adminToken, original.id)).every(seat => seat.available), true)
  console.log('PASS 5: response lost after actual A5 commit; no replay; GET recovers exact seat and owner cancellation restores it')
  assert.deepEqual(exceptions, [])
  console.log('PASS: five real reserved-seating browser groups; zero uncaught exceptions; all 40 seats restored with retained cancelled history')
} catch (error) {
  console.error(`FAIL at ${step}: ${error.name}; sensitive request details withheld`)
  process.exitCode = 1
} finally {
  try {
    if (createdEventId) for (const auth of [firstToken, secondToken]) {
      const history = await api('/api/bookings/me', auth)
      assert.equal(history.status, 200)
      for (const booking of history.data.filter(item => item.event_id === createdEventId && item.status === 'confirmed')) {
        assert.equal((await api(`/api/bookings/${booking.id}/cancel`, auth, 'POST')).status, 200)
      }
    }
  } finally { await Promise.all(browsers.map(browser => browser.close())) }
}
