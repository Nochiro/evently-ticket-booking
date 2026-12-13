import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from 'playwright'

// H03 T96. Existing fictional local accounts; only our own booking is cancelled.
const root = resolve(import.meta.dirname, '../..'), base = 'http://localhost:5173'
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
async function api(path, token, method = 'GET', body) {
  const response = await fetch(base + path, { method, headers: {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(body ? { 'Content-Type': 'application/json' } : {}),
  }, ...(body ? { body: JSON.stringify(body) } : {}) })
  return { status: response.status, data: response.status === 204 ? null : await response.json() }
}
async function bearer(role) {
  const response = await api('/api/auth/login', null, 'POST', {
    email: credentials[`${role}Email`], password: credentials[`${role}Password`],
  })
  assert.equal(response.status, 200); return response.data.access_token
}
async function signIn(page, role, destination) {
  await page.goto(`${base}/login?next=${encodeURIComponent(destination)}`)
  await page.getByLabel('Email address').fill(credentials[`${role}Email`])
  await page.getByLabel('Password', { exact: true }).fill(credentials[`${role}Password`])
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByRole('navigation', { name: 'Main navigation' }).waitFor()
}
const channel = process.env.EVENTLY_BROWSER_CHANNEL ?? 'msedge'
const browser = await chromium.launch({ channel, headless: true })
const customerContext = await browser.newContext(), adminContext = await browser.newContext()
const customer = await customerContext.newPage(), admin = await adminContext.newPage()
const errors = []
for (const page of [customer, admin]) page.on('pageerror', error => errors.push(error.name))
let bookingId, customerToken, step = 'cookie restoration'
try {
  await signIn(customer, 'customer', '/bookings')
  await customer.getByRole('heading', { name: 'My Bookings', exact: true }).waitFor()
  const cookie = (await customerContext.cookies()).find(cookie => cookie.name === 'evently_session')
  assert.ok(cookie?.httpOnly); assert.equal(cookie.sameSite, 'Lax'); assert.equal(cookie.secure, false)
  assert.ok(cookie.expires * 1000 <= Date.now() + 1801000)
  assert.equal(await customer.evaluate(() => document.cookie.includes('evently_session')), false)
  assert.deepEqual(await customer.evaluate(() => [localStorage.length, sessionStorage.length]), [0, 0])
  const reads = []
  const observe = request => { if (request.url().includes('/api/')) reads.push(request.method()) }
  customer.on('request', observe)
  await customer.reload()
  await customer.locator('.bookings-page[aria-busy="false"]').waitFor()
  customer.off('request', observe)
  assert.equal(new URL(customer.url()).pathname, '/bookings')
  assert.ok(reads.length >= 2 && reads.every(method => method === 'GET'))
  console.log('PASS: refresh restores protected bookmark through GET only; HttpOnly/Lax/fixed expiry and no token in web storage')

  step = 'context and role isolation'
  await signIn(admin, 'admin', '/admin')
  await admin.locator('.admin-page[aria-busy="false"]').waitFor()
  await customer.goto(base + '/admin')
  await customer.getByRole('heading', { name: 'This area is for administrators.', exact: true }).waitFor()
  assert.equal((await customerContext.request.get(base + '/api/events?scope=all')).status(), 403)
  const restored = await (await customerContext.request.get(base + '/api/auth/session')).json()
  const administrator = await (await adminContext.request.get(base + '/api/auth/session')).json()
  assert.equal(restored.user.role, 'customer'); assert.equal(administrator.user.role, 'admin')
  assert.notEqual(restored.user.id, administrator.user.id)
  console.log('PASS: independent cookie contexts retain separate identities; refreshed customer cannot enter administrator routes/API')

  step = 'CSRF boundaries'
  const missing = base + '/api/bookings/00000000-0000-0000-0000-000000000999/cancel'
  assert.equal((await customerContext.request.post(missing, { headers: { Origin: base } })).status(), 403)
  assert.equal((await customerContext.request.post(missing, { headers: { Origin: 'https://evil.example', 'X-CSRF-Token': restored.csrf_token } })).status(), 403)
  assert.equal((await customerContext.request.post(missing, { headers: { Origin: base, 'X-CSRF-Token': restored.csrf_token } })).status(), 404)
  console.log('PASS: absent CSRF/untrusted Origin rejected before mutation; trusted session-bound header reaches owner lookup')

  step = 'uncertain booking and refresh'
  customerToken = await bearer('customer')
  const events = await api('/api/events', customerToken)
  const event = events.data.find(event => event.event_code === 'DEMO-CLAY' && event.available_seats > 0)
  assert.ok(event, 'Fictional GA workshop must have capacity')
  await customer.goto(`${base}/events/${event.id}`)
  await customer.getByRole('textbox', { name: 'Tickets', exact: true }).waitFor()
  let writes = 0
  await customer.route(`**/api/events/${event.id}/book`, async route => {
    writes++
    const response = await route.fetch()
    assert.equal(response.status(), 201)
    bookingId = (await response.json()).id
    await route.abort('failed')
  })
  await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await customer.getByRole('alert').filter({ hasText: 'outcome is uncertain' }).waitFor()
  await customer.reload()
  await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).waitFor()
  await customer.goto(base + '/bookings')
  await customer.getByRole('article', { name: `Booking ${bookingId}`, exact: true }).waitFor()
  assert.equal(writes, 1)
  assert.equal((await api('/api/bookings/me', customerToken)).data.filter(item => item.id === bookingId).length, 1)
  assert.equal((await api(`/api/bookings/${bookingId}/cancel`, customerToken, 'POST')).status, 200)
  bookingId = undefined
  assert.equal((await api(`/api/events/${event.id}`, customerToken)).data.available_seats, event.available_seats)
  console.log('PASS: lost response after real commit survives refresh with one booking, no replay, and exact owner cancellation restoration; Bearer clients remain compatible')

  step = 'logout and independence'
  await customer.getByRole('button', { name: 'Sign out', exact: true }).click()
  await customer.getByLabel('Email address').waitFor()
  assert.equal((await customerContext.cookies()).some(cookie => cookie.name === 'evently_session'), false)
  await customer.reload(); await customer.getByLabel('Email address').waitFor()
  assert.equal((await customerContext.request.get(base + '/api/bookings/me')).status(), 401)
  await admin.reload(); await admin.locator('.admin-page[aria-busy="false"]').waitFor()
  console.log('PASS: logout clears browser cookie and protected API access after refresh; other administrator context remains authenticated')

  step = 'fixed browser expiry'
  const timed = await (await browser.newContext()).newPage()
  await timed.clock.install()
  await signIn(timed, 'customer', '/events')
  await timed.locator('.explore-page[aria-busy="false"]').waitFor()
  await timed.clock.fastForward(1801000)
  await timed.getByLabel('Email address').waitFor()
  await timed.getByRole('alert').filter({ hasText: 'Your session expired.' }).waitFor()
  assert.deepEqual(errors, [])
  console.log(`PASS: fixed expiry prompts reauthentication; six session groups pass in ${channel} ${browser.version()} with no uncaught page exceptions`)
} catch (error) {
  console.error(`FAIL: ${step}: ${error.name}; sensitive details withheld`)
  process.exitCode = 1
} finally {
  if (bookingId && customerToken) assert.ok([200, 409].includes((await api(`/api/bookings/${bookingId}/cancel`, customerToken, 'POST')).status))
  await browser.close()
}
