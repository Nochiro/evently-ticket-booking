import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from 'playwright'

// Only the named local enhancement project. No reset; cleanup cancels our own bookings.
const root = resolve(import.meta.dirname, '../..'), base = 'http://localhost:5173'
const shots = resolve(root, process.env.EVENTLY_SCREENSHOT_DIRECTORY ?? 'screenshots/phase-5b-polish')
await mkdir(shots, { recursive: true })
const credentialPath = resolve(root, '.verification/capacity-customers.json')
const customers = existsSync(credentialPath) ? JSON.parse(await readFile(credentialPath, 'utf8')) : [
  { name: 'Mira demo', email: 'mira-capacity@example.com', password: randomBytes(24).toString('hex') },
  { name: 'Dev demo', email: 'dev-capacity@example.com', password: randomBytes(24).toString('hex') },
]
if (!existsSync(credentialPath)) await writeFile(credentialPath, JSON.stringify(customers))
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
async function api(path, token, method = 'GET', body) {
  const response = await fetch(base + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) })
  return { status: response.status, data: response.status === 204 ? null : await response.json() }
}
async function token(account) {
  const result = await api('/api/auth/login', null, 'POST', { email: account.email, password: account.password })
  assert.equal(result.status, 200); return result.data.access_token
}
function sql(query) {
  return execFileSync('docker', ['compose', '-p', 'evently-reserved', 'exec', '-T', 'db', 'psql', '-U', 'evently_dev', '-d', 'evently_dev', '-tAc', query], { cwd: root, encoding: 'utf8' }).trim()
}
function databaseState() {
  return JSON.parse(sql(`SELECT json_agg(s ORDER BY event_code) FROM (
    SELECT e.event_code, e.total_capacity, e.available_seats,
    (SELECT COALESCE(sum(tickets),0) FROM bookings b WHERE b.event_id=e.id AND status='confirmed') AS confirmed,
    (SELECT count(*) FROM booking_seats s WHERE s.event_id=e.id AND active) AS active_seats,
    (SELECT count(*) FROM event_seats s WHERE s.event_id=e.id) AS seat_count,
    e.seating_mode FROM events e WHERE e.event_code LIKE 'DEMO5B-%') s`))
}
function checkDatabase(code, available) {
  const states = databaseState()
  for (const state of states) {
    assert.equal(state.available_seats + state.confirmed, state.total_capacity)
    if (state.seating_mode === 'reserved') {
      assert.equal(state.seat_count, state.total_capacity)
      assert.equal(state.active_seats, state.confirmed)
    } else assert.equal(state.active_seats, 0)
  }
  assert.equal(states.find(state => state.event_code === code).available_seats, available)
  assert.equal(sql('SELECT count(*) FROM (SELECT seat_id FROM booking_seats WHERE active GROUP BY seat_id HAVING count(*)>1) s'), '0')
  assert.equal(sql("SELECT count(*) FROM booking_seats s JOIN bookings b ON b.id=s.booking_id WHERE s.active<>(b.status='confirmed')"), '0')
  return states
}
function unrelatedFingerprint() {
  return sql(`SELECT md5(COALESCE(json_agg(s ORDER BY id)::text,'')) FROM (
    SELECT e.id, to_jsonb(e)::text AS event, (SELECT json_agg(b ORDER BY b.id)::text FROM bookings b WHERE b.event_id=e.id) AS bookings
    FROM events e WHERE e.event_code NOT LIKE 'DEMO5B-%') s`)
}
const flagshipBookingCount = () => Number(sql("SELECT count(*) FROM bookings b JOIN events e ON e.id=b.event_id WHERE e.event_code='DEMO5B-STORIES'"))
const before = unrelatedFingerprint(), browsers = [], errors = [], cleanup = []
async function page(account, next) {
  const browser = await chromium.launch({ channel: 'msedge', headless: true }); browsers.push(browser)
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 }, reducedMotion: 'reduce' })
  page.on('pageerror', error => errors.push(error.name))
  await page.goto(`${base}/login?next=${encodeURIComponent(next)}`)
  await page.getByLabel('Email address').fill(account.email)
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  return page
}
async function navigate(page, path) {
  await page.evaluate(path => { history.pushState({}, '', path); window.dispatchEvent(new PopStateEvent('popstate')) }, path)
}
async function shot(page, name) { await page.screenshot({ path: resolve(shots, `${name}.png`), fullPage: true }) }
const seat = (page, label) => page.getByRole('button', { name: new RegExp(`^Seat ${label},`) })
async function book(page, name, eventId, auth) {
  const response = page.waitForResponse(response => response.url().endsWith(`/api/events/${eventId}/book`) && response.request().method() === 'POST')
  await page.getByRole('button', { name, exact: true }).click()
  const result = await response; assert.equal(result.status(), 201)
  const booking = await result.json(); cleanup.push({ id: booking.id, token: auth })
  await page.getByRole('heading', { name: "You're going.", exact: true }).waitFor()
  return booking
}
async function cancel(page, booking) {
  await page.getByRole('link', { name: 'View My Bookings', exact: true }).click()
  const row = page.getByRole('article', { name: `Booking ${booking.id}`, exact: true })
  await row.getByRole('button', { name: `Cancel booking ${booking.id}`, exact: true }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Cancel booking', exact: true }).click()
  await row.getByText('Cancelled', { exact: true }).waitFor()
}
let step = 'initial catalogue'
try {
  for (const customer of customers) assert.ok([201, 409].includes((await api('/api/auth/register', null, 'POST', customer)).status))
  const [firstToken, secondToken] = await Promise.all(customers.map(token))
  const catalogue = (await api('/api/events', firstToken)).data
  const find = code => { const event = catalogue.find(event => event.event_code === `DEMO5B-${code}`); assert.ok(event); return event }
  const flagship = find('STORIES'), path = `/events/${flagship.id}`
  const initial = checkDatabase('DEMO5B-STORIES', 1)
  const initialBookings = flagshipBookingCount()
  assert.equal(find('LISTEN').available_seats, 0)
  assert.equal(find('WORKSHOP').available_seats, 1)
  assert.equal(find('FESTIVAL').available_seats, 320)
  await writeFile(resolve(root, '.verification/polish-db-initial.json'), JSON.stringify(initial, null, 2))
  const first = await page(customers[0], '/events'), second = await page(customers[1], path)
  await first.getByRole('article', { name: flagship.name }).filter({ hasText: 'Reserved seating' }).waitFor()
  await shot(first, 'catalogue-1440')
  console.log('PASS 1: genuine seven-event catalogue, varied capacity and initial sold-out/last-place scenarios')

  step = 'venue dimensions and responsive maps'
  for (const [code, rows, columns, occupied] of [['ORBIT', 5, 8, 16], ['CINEMA', 8, 12, 60], ['LISTEN', 4, 6, 24], ['JAZZ', 10, 12, 85]]) {
    const item = find(code); await navigate(first, `/events/${item.id}`)
    await first.getByRole('button', { name: new RegExp(`^Seat ${String.fromCharCode(64 + rows)}${columns},`) }).waitFor()
    assert.equal(await first.getByRole('group', { name: /^Row / }).count(), rows)
    assert.equal(await first.getByRole('button', { name: /^Seat .*booked$/ }).count(), occupied)
    if (code === 'CINEMA') await first.getByText('Screen / front', { exact: true }).waitFor()
    if (code === 'LISTEN') assert.equal(await first.getByRole('button', { name: 'Booking unavailable', exact: true }).isDisabled(), true)
    for (const width of [320, 390, 768, 1440]) {
      await first.setViewportSize({ width, height: 1100 })
      assert.equal(await first.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
    }
    await shot(first, `venue-${code.toLowerCase()}-1440`)
  }
  console.log('PASS 2: four configured venue maps, truthful occupancy, screen orientation and 320–1440px reflow')

  step = 'both customers select the actual final seat'
  await navigate(first, path)
  const map = (await api(`/api/events/${flagship.id}/seats`, firstToken)).data
  const last = map.filter(seat => seat.available); assert.equal(last.length, 1)
  const label = last[0].label
  for (const page of [first, second]) {
    await seat(page, label).waitFor()
    assert.equal(await page.getByRole('button', { name: /^Seat .*booked$/ }).count(), 39)
    assert.equal(await seat(page, label).isEnabled(), true)
    await seat(page, label).focus(); await page.keyboard.press('Space')
    assert.equal(await seat(page, label).getAttribute('aria-pressed'), 'true')
  }
  await shot(first, 'last-seat-selected-1440')
  await second.setViewportSize({ width: 390, height: 1000 })
  await second.getByRole('button', { name: 'Choose tickets', exact: true }).click()
  await shot(second, 'last-seat-selected-390')
  console.log('PASS 3: two independent customer browsers see and keyboard-select the same final seat; selection is not a hold')

  step = 'successful final-seat booking and sold-out catalogue'
  const booking = await book(first, 'Book 1 ticket', flagship.id, firstToken)
  assert.deepEqual(booking.seats, [{ id: last[0].id, label }])
  assert.equal(booking.total_price, '180.00')
  checkDatabase('DEMO5B-STORIES', 0)
  assert.equal(flagshipBookingCount(), initialBookings + 1)
  await shot(first, 'final-seat-confirmed-1440')
  const staleResponse = second.waitForResponse(response => response.url().endsWith(`/api/events/${flagship.id}/book`) && response.request().method() === 'POST')
  await second.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  const refused = await staleResponse; assert.equal(refused.status(), 409)
  assert.equal((await refused.json()).error.code, 'SEATS_UNAVAILABLE')
  await second.getByText(`No longer available: ${label}. Choose alternatives.`, { exact: true }).waitFor()
  await second.getByText('Sold out', { exact: true }).waitFor()
  assert.equal(await second.getByRole('button', { name: 'Booking unavailable', exact: true }).isDisabled(), true)
  assert.equal(await second.getByRole('button', { name: /^Seat .*booked$/ }).count(), 40)
  checkDatabase('DEMO5B-STORIES', 0)
  assert.equal(flagshipBookingCount(), initialBookings + 1)
  await shot(second, 'stale-customer-conflict-390')
  await navigate(second, '/events')
  const card = second.getByRole('article', { name: flagship.name }).filter({ hasText: 'Reserved seating' })
  await card.getByText('Sold out', { exact: true }).waitFor()
  assert.equal(await card.getByRole('button', { name: `Book ${flagship.name}`, exact: true }).isDisabled(), true)
  await shot(second, 'sold-out-catalogue-390')
  assert.equal((await api(`/api/events/${flagship.id}/book`, secondToken, 'POST', { tickets: 1 })).status, 409)
  checkDatabase('DEMO5B-STORIES', 0)
  console.log('PASS 4: sequential stale-browser scenario: 201 then 409; 40 confirmed seats, zero inventory, disabled sold-out catalogue')

  step = 'owner cancellation and duplicate rejection'
  assert.equal((await api(`/api/bookings/${booking.id}/cancel`, secondToken, 'POST')).status, 404)
  await cancel(first, booking)
  checkDatabase('DEMO5B-STORIES', 1)
  assert.equal(flagshipBookingCount(), initialBookings + 1)
  assert.equal((await api(`/api/bookings/${booking.id}/cancel`, firstToken, 'POST')).status, 409)
  checkDatabase('DEMO5B-STORIES', 1)
  await navigate(second, path)
  await seat(second, label).waitFor()
  assert.equal(await seat(second, label).isEnabled(), true)
  await second.getByText('Last seat', { exact: true }).waitFor()
  assert.equal(await second.getByRole('button', { name: /^Seat .*available$/ }).count(), 1)
  await second.getByRole('button', { name: 'Choose tickets', exact: true }).click()
  await shot(second, 'cancellation-restored-390')
  await second.setViewportSize({ width: 1440, height: 1100 }); await shot(second, 'cancellation-restored-1440')
  console.log('PASS 5: owner workflow restores only the final seat; non-owner 404 and repeat cancellation 409 preserve 39/40')

  step = 'general admission exhaustion and tickets-only compatibility'
  for (const [code, quantity, initialAvailable] of [['WORKSHOP', 1, 1], ['FESTIVAL', 2, 320]]) {
    const item = find(code)
    await navigate(first, `/events/${item.id}`)
    const input = first.getByRole('textbox', { name: 'Tickets', exact: true })
    await input.fill(String(quantity))
    const booked = await book(first, `Book ${quantity} ${quantity === 1 ? 'ticket' : 'tickets'}`, item.id, firstToken)
    assert.deepEqual(booked.seats, [])
    checkDatabase(item.event_code, initialAvailable - quantity)
    if (code === 'WORKSHOP') {
      assert.equal((await api(`/api/events/${item.id}/book`, secondToken, 'POST', { tickets: 1 })).status, 409)
      checkDatabase(item.event_code, 0)
    }
    await cancel(first, booked); checkDatabase(item.event_code, initialAvailable)
  }
  console.log('PASS 6: GA final-ticket exhaustion rejects overbooking; original tickets:2 request and normal cancellations preserve capacity')

  step = 'administrator reserved additions and history restrictions'
  const admin = await page({ email: credentials.adminEmail, password: credentials.adminPassword }, '/admin/new')
  await admin.getByLabel('Event code', { exact: true }).fill(`POLISH-CHECK-${Date.now()}`)
  await admin.getByLabel('Event name', { exact: true }).fill('Fictional layout verification')
  await admin.getByLabel('Venue', { exact: true }).fill('Test stage, Bengaluru')
  await admin.getByLabel('Category', { exact: true }).fill('Theatre')
  await admin.getByLabel('Event date & time (IST)').fill(new Date(Date.now() + 10 * 86400000 + 19800000).toISOString().slice(0, 16))
  await admin.getByLabel('Ticket price (INR)').fill('90.25')
  await admin.getByLabel('Booking mode').selectOption('reserved')
  await admin.getByLabel('Rows', { exact: true }).fill('2')
  await admin.getByLabel('Seats per row', { exact: true }).fill('3')
  await admin.getByRole('button', { name: 'Create event', exact: true }).click()
  await admin.getByText('Event created.', { exact: true }).waitFor()
  const adminToken = await token({ email: credentials.adminEmail, password: credentials.adminPassword })
  const created = (await api('/api/events?scope=all', adminToken)).data.find(event => event.name === 'Fictional layout verification')
  assert.ok(created)
  await admin.getByRole('button', { name: 'Add seats to Fictional layout verification', exact: true }).click()
  await admin.getByRole('dialog').getByLabel('Seats to add', { exact: true }).fill('2')
  await admin.getByRole('dialog').getByRole('button', { name: 'Add seats', exact: true }).click()
  await admin.getByRole('dialog').waitFor({ state: 'hidden' })
  const added = await api(`/api/events/${created.id}`, adminToken)
  assert.equal(added.data.total_capacity, 8); assert.equal(added.data.available_seats, 8)
  assert.equal((await api(`/api/events/${created.id}/seats`, adminToken)).data.at(-1).label, 'C2')
  assert.equal((await api(`/api/events/${created.id}`, adminToken, 'DELETE')).status, 204)
  assert.equal((await api(`/api/events/${flagship.id}`, adminToken, 'DELETE')).data.error.code, 'EVENT_HAS_BOOKINGS')
  assert.equal((await api(`/api/events/${flagship.id}`, adminToken, 'PUT', { event_datetime: new Date(Date.now() + 20 * 86400000).toISOString() })).data.error.code, 'SCHEDULE_LOCKED')
  assert.equal(unrelatedFingerprint(), before)
  assert.deepEqual(checkDatabase('DEMO5B-STORIES', 1), initial)
  assert.deepEqual(errors, [])
  await writeFile(resolve(root, '.verification/polish-db-final.json'), JSON.stringify(databaseState(), null, 2))
  console.log('PASS 7: admin configured layout/addition, partial row, deletion/schedule guards; unrelated records unchanged and initial availability restored')
} catch (error) {
  console.error(`FAIL ${step}: ${error.name}; sensitive request details withheld`); process.exitCode = 1
} finally {
  // Normal owner-only cancellation, including cleanup after an interrupted assertion.
  for (const booking of cleanup) {
    const response = await api(`/api/bookings/${booking.id}/cancel`, booking.token, 'POST')
    if (![200, 409].includes(response.status)) { console.error('Own demo booking cleanup needs review'); process.exitCode = 1 }
  }
  await Promise.all(browsers.map(browser => browser.close()))
}
