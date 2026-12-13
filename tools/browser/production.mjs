import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from 'playwright'

// T100. Fixed loopback target only: never run this script against a cloud database.
const base = 'https://localhost:18443'
process.chdir(resolve(import.meta.dirname, '../..'))
const credentials = JSON.parse(await readFile('.verification/phase7-production-credentials.json', 'utf8'))
credentials.customerEmail = `phase7-${randomUUID()}@example.com`
credentials.otherEmail = `phase7-${randomUUID()}@example.com`
const browser = await chromium.launch({ channel: process.env.EVENTLY_BROWSER_CHANNEL ?? 'msedge', headless: true })
const customerContext = await browser.newContext({ ignoreHTTPSErrors: true })
const adminContext = await browser.newContext({ ignoreHTTPSErrors: true })
const otherContext = await browser.newContext({ ignoreHTTPSErrors: true })
const customer = await customerContext.newPage(), admin = await adminContext.newPage(), other = await otherContext.newPage()
const errors = [], pending = []
for (const page of [customer, admin, other]) page.on('pageerror', error => errors.push(error.name))
let step = 'static and API boundaries', token
async function api(context, path, method = 'GET', data, headers = {}) {
  return context.request.fetch(base + path, { method, ...(data ? { data } : {}), headers })
}
async function login(page, role, destination) {
  await page.goto(`${base}/login?next=${encodeURIComponent(destination)}`)
  await page.getByLabel('Email address').fill(credentials[role + 'Email'])
  await page.getByLabel('Password', { exact: true }).fill(credentials[role + 'Password'])
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByRole('navigation', { name: 'Main navigation' }).waitFor()
}
async function current(path) {
  return (await api(customerContext, path.startsWith('/api/') ? path : '/api' + path, 'GET', undefined, { Authorization: `Bearer ${token}` })).json()
}
async function restoreBooking(booking) {
  const response = await api(customerContext, `/api/bookings/${booking.id}/cancel`, 'POST', undefined, { Authorization: `Bearer ${token}` })
  assert.ok([200, 409].includes(response.status()))
}
try {
  const root = await api(customerContext, '/')
  assert.equal(root.status(), 200)
  assert.equal(root.headers()['cache-control'], 'no-cache')
  const html = await root.text()
  const asset = html.match(/src="(\/assets\/[^\"]+\.js)"/)[1]
  const script = await api(customerContext, asset)
  assert.equal(script.status(), 200)
  assert.equal(script.headers()['cache-control'], 'public, max-age=31536000, immutable')
  for (const path of ['/api/unknown', '/api/events/', '/assets/unknown.js', '/unknown.js']) assert.equal((await api(customerContext, path)).status(), 404)
  assert.equal((await api(customerContext, '/api/unknown', 'POST', {})).status(), 404)
  assert.equal((await api(customerContext, '/api/auth/me', 'POST', {})).status(), 405)
  assert.equal((await api(customerContext, '/api/events')).status(), 401)
  assert.equal((await api(customerContext, '/health/ready')).status(), 200)
  assert.equal((await api(customerContext, '/openapi.json')).status(), 200)
  assert.equal((await api(customerContext, '/docs')).status(), 200)
  console.log('PASS: actual production HTML/assets/cache/API/health/docs boundaries over local HTTPS')

  step = 'registration and session restoration'
  await customer.goto(base + '/register')
  await customer.getByLabel('Your name').fill('Fictional production reviewer')
  await customer.getByLabel('Email address').fill(credentials.customerEmail)
  await customer.getByLabel('Password', { exact: true }).fill(credentials.customerPassword)
  await customer.getByRole('button', { name: 'Create account', exact: true }).click()
  await customer.getByRole('heading', { name: "You're on the list.", exact: true }).waitFor()
  await login(customer, 'customer', '/bookings')
  await customer.locator('.bookings-page[aria-busy="false"]').waitFor()
  const cookie = (await customerContext.cookies()).find(item => item.name === '__Host-evently_session')
  assert.ok(cookie?.secure && cookie.httpOnly)
  assert.equal(cookie.path, '/'); assert.equal(cookie.sameSite, 'Lax')
  assert.equal(await customer.evaluate(() => document.cookie.includes('evently_session')), false)
  assert.deepEqual(await customer.evaluate(() => [localStorage.length, sessionStorage.length]), [0, 0])
  const requests = []
  const observe = request => { if (request.url().includes('/api/')) requests.push(request.method()) }
  customer.on('request', observe)
  await customer.reload(); await customer.locator('.bookings-page[aria-busy="false"]').waitFor()
  customer.off('request', observe)
  assert.ok(requests.length >= 2 && requests.every(method => method === 'GET'))
  console.log('PASS: real UI registration/login, Secure HttpOnly host cookie, no web-storage tokens and protected refresh through GET only')

  step = 'Bearer, CSRF and administrator isolation'
  const bearer = await api(customerContext, '/api/auth/login', 'POST', { email: credentials.customerEmail, password: credentials.customerPassword })
  assert.equal(bearer.status(), 200); token = (await bearer.json()).access_token
  assert.equal((await api(customerContext, '/api/bookings/me', 'GET', undefined, { Authorization: `Bearer ${token}` })).status(), 200)
  assert.equal((await api(customerContext, '/api/events?scope=all')).status(), 403)
  assert.equal((await api(customerContext, '/api/events', 'POST', {}, { Authorization: `Bearer ${token}` })).status(), 403)
  const session = await (await api(customerContext, '/api/auth/session')).json()
  const missing = '/api/bookings/00000000-0000-0000-0000-000000000999/cancel'
  for (const headers of [{ Origin: base }, { Origin: 'https://evil.example', 'X-CSRF-Token': session.csrf_token }]) assert.equal((await api(customerContext, missing, 'POST', undefined, headers)).status(), 403)
  assert.equal((await api(customerContext, missing, 'POST', undefined, { Origin: base, 'X-CSRF-Token': session.csrf_token })).status(), 404)
  await login(admin, 'admin', '/admin'); await admin.locator('.admin-page[aria-busy="false"]').waitFor()
  assert.equal((await api(adminContext, '/api/events?scope=all')).status(), 200)
  console.log('PASS: mandatory Bearer contract, cookie CSRF rejection and separate server-enforced customer/admin identities')

  step = 'catalogue and varied layouts'
  const events = await current('/api/events')
  assert.equal(events.length, 7)
  const find = code => events.find(item => item.event_code === 'DEMO5B-' + code)
  const initial = events.map(item => ({ id: item.id, code: item.event_code, available: item.available_seats, datetime: item.event_datetime }))
  for (const [code, rows, columns] of [['STORIES', 5, 8], ['CINEMA', 8, 12], ['LISTEN', 4, 6], ['JAZZ', 10, 12]]) {
    const layout = await current(`/api/events/${find(code).id}/seats`)
    assert.equal(Math.max(...layout.map(item => item.row_number)), rows)
    assert.equal(Math.max(...layout.map(item => item.seat_number)), columns)
  }
  assert.equal((await current('/api/events/search?name=Stories')).length, 1)
  assert.ok(events.every(item => Date.parse(item.event_datetime) > Date.now() + 60 * 86400000))
  console.log('PASS: seven real future demo events, protected search and four distinct reserved layouts')

  step = 'reserved final seat and second-account conflict'
  assert.equal((await api(otherContext, '/api/auth/register', 'POST', { name: 'Other fictional reviewer', email: credentials.otherEmail, password: credentials.otherPassword })).status(), 201)
  await other.clock.install()
  await login(other, 'other', '/events/' + find('STORIES').id)
  const flagship = find('STORIES'), path = `/events/${flagship.id}`
  await customer.goto(base + path)
  const available = (await current(path + '/seats')).find(item => item.available)
  assert.ok(available)
  const seat = page => page.getByRole('button', { name: new RegExp(`^Seat ${available.label},`) })
  await seat(other).click(); await seat(customer).click()
  const bookingResponse = customer.waitForResponse(response => response.url().endsWith(path + '/book') && response.request().method() === 'POST')
  await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  const committed = await bookingResponse
  assert.equal(committed.status(), 201)
  const booking = await committed.json(); pending.push(booking)
  await customer.getByRole('heading', { name: "You're going.", exact: true }).waitFor()
  const conflictResponse = other.waitForResponse(response => response.url().endsWith(path + '/book') && response.request().method() === 'POST')
  await other.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  assert.equal((await conflictResponse).status(), 409)
  assert.equal((await current(path)).available_seats, 0)
  await customer.goto(base + path)
  assert.ok(await customer.getByRole('button', { name: 'Booking unavailable', exact: true }).isDisabled())
  assert.equal((await api(adminContext, `/api/bookings/${booking.id}/cancel`, 'POST', undefined, { Origin: base, 'X-CSRF-Token': (await (await api(adminContext, '/api/auth/session')).json()).csrf_token })).status(), 404)
  await customer.goto(base + '/bookings')
  const row = customer.getByRole('article', { name: `Booking ${booking.id}`, exact: true })
  await row.getByRole('button', { name: `Cancel booking ${booking.id}`, exact: true }).click()
  await customer.getByRole('dialog').getByRole('button', { name: 'Cancel booking', exact: true }).click()
  await row.getByText('Cancelled', { exact: true }).waitFor()
  pending.splice(pending.indexOf(booking), 1)
  assert.equal((await current(path)).available_seats, 1)
  console.log('PASS: actual reserved final-seat booking, stale second-customer conflict, sold-out control and exact owner-only cancellation restoration')

  step = 'general-admission final ticket'
  const workshop = find('WORKSHOP'), workshopPath = `/events/${workshop.id}`
  await customer.goto(base + workshopPath)
  await customer.getByRole('textbox', { name: 'Tickets', exact: true }).waitFor()
  const gaResponse = customer.waitForResponse(response => response.url().endsWith(workshopPath + '/book') && response.request().method() === 'POST')
  await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  const ga = await gaResponse; assert.equal(ga.status(), 201)
  const gaBooking = await ga.json(); pending.push(gaBooking)
  assert.deepEqual(gaBooking.seats, [])
  assert.equal((await current(workshopPath)).available_seats, 0)
  await customer.goto(base + workshopPath)
  assert.ok(await customer.getByRole('button', { name: 'Booking unavailable', exact: true }).isDisabled())
  await restoreBooking(gaBooking); pending.splice(pending.indexOf(gaBooking), 1)
  assert.equal((await current(workshopPath)).available_seats, 1)
  console.log('PASS: quantity-only GA booking exhausts final ticket, disables sold-out booking and Bearer owner cancellation restores exactly one')

  step = 'logout, fixed expiry and final preservation'
  await customer.getByRole('button', { name: 'Sign out', exact: true }).click()
  await customer.getByLabel('Email address').waitFor()
  assert.equal((await customerContext.cookies()).some(item => item.name === '__Host-evently_session'), false)
  await customer.reload(); await customer.getByLabel('Email address').waitFor()
  assert.equal((await api(customerContext, '/api/bookings/me')).status(), 401)
  await admin.reload(); await admin.locator('.admin-page[aria-busy="false"]').waitFor()
  await other.clock.fastForward(1801000)
  await other.getByLabel('Email address').waitFor()
  const final = await current('/api/events')
  assert.deepEqual(final.map(item => ({ id: item.id, code: item.event_code, available: item.available_seats, datetime: item.event_datetime })), initial)
  assert.deepEqual(errors, [])
  await writeFile('.verification/phase7-production-browser-state.json', JSON.stringify({ credentials, initial }))
  console.log(`PASS: logout clears session after refresh, other context persists, fixed expiry requires login and all seven original availabilities/dates restored; 7 groups in ${browser.version()}`)
} catch (error) {
  console.error(`FAIL: ${step}: ${error.name}; sensitive details withheld`)
  process.exitCode = 1
} finally {
  for (const booking of pending) await restoreBooking(booking)
  await browser.close()
}
