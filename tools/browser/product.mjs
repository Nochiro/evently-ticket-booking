import assert from 'node:assert/strict'
import { mkdir, readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { randomBytes } from 'node:crypto'
import { chromium } from 'playwright'

// Local development only. Credentials never enter output, screenshots or Git.
// prepare.mjs provisions fictional fixtures through the real API and admin CLI.
const root = fileURLToPath(new URL('../../', import.meta.url))
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
const ids = JSON.parse(await readFile(resolve(root, '.verification/phase5-demo-events.json'), 'utf8'))
const base = 'http://localhost:5173'
const shots = resolve(root, process.env.EVENTLY_SCREENSHOT_DIRECTORY ?? 'screenshots/phase-5')
await mkdir(shots, { recursive: true })
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const exceptions = []
const contexts = []
const ownBookings = []
let step = 'initialization'
let checks = 0
const pass = message => { checks++; console.log(`PASS ${checks}: ${message}`) }
async function context() {
  const value = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' })
  contexts.push(value)
  value.on('page', page => page.on('pageerror', error => exceptions.push(error.name)))
  return value
}
async function api(path, token, method = 'GET', body) {
  const response = await fetch(base + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) })
  return { status: response.status, data: response.status === 204 ? null : await response.json() }
}
async function token(role) {
  const result = await api('/api/auth/login', null, 'POST', { email: credentials[`${role}Email`], password: credentials[`${role}Password`] })
  assert.equal(result.status, 200)
  return result.data.access_token
}
async function signIn(page, role, next = '/events') {
  // A persistent session needs explicit logout before deliberate account switching.
  const signOut = page.getByRole('button', { name: 'Sign out', exact: true })
  if (await signOut.isVisible()) {
    await signOut.click()
    await page.getByLabel('Email address').waitFor()
  }
  await page.goto(`${base}/login?next=${encodeURIComponent(next)}`)
  await page.getByLabel('Email address').fill(credentials[`${role}Email`])
  await page.getByLabel('Password', { exact: true }).fill(credentials[`${role}Password`])
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByRole('navigation', { name: 'Main navigation' }).waitFor({ state: 'attached' })
}
async function nav(page, name) {
  const menu = page.getByRole('button', { name: 'Menu', exact: true })
  if (await menu.isVisible()) await menu.click()
  await page.getByRole('navigation').getByRole('link', { name, exact: true }).click()
}
async function ready(page, selector) { await page.locator(`${selector}[aria-busy="false"]`).waitFor() }
async function screenshot(page, name, fullPage = true) { await page.screenshot({ path: resolve(shots, `${name}.png`), fullPage }) }
async function noOverflow(page) { assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true) }
async function focused(locator) { assert.equal(await locator.evaluate(element => element === document.activeElement), true) }
async function event(page, id) { await page.locator(`a[href="/events/${id}"]`).first().click(); await page.getByRole('textbox', { name: 'Tickets', exact: true }).waitFor() }
async function cancel(page, id) {
  const row = page.getByRole('article', { name: `Booking ${id}`, exact: true })
  await row.getByRole('button', { name: `Cancel booking ${id}`, exact: true }).click()
  const dialog = page.getByRole('dialog')
  await focused(dialog.getByRole('button', { name: 'Keep booking', exact: true }))
  await dialog.getByRole('button', { name: 'Cancel booking', exact: true }).click()
  await dialog.waitFor({ state: 'detached' })
  await row.getByText('Cancelled', { exact: true }).waitFor()
  await focused(page.getByRole('status').filter({ hasText: 'Booking cancelled.' }))
}
const dateInIst = iso => new Date(Date.parse(iso) + 19800000).toISOString().slice(0, 10)

try {
  const customer = await (await context()).newPage()
  step = 'registration and invalid credentials'
  await customer.goto(`${base}/register`)
  await customer.getByLabel('Your name').fill('New reader')
  await customer.getByLabel('Email address').fill(credentials.customerEmail)
  await customer.getByLabel('Password', { exact: true }).fill(credentials.customerPassword)
  await customer.getByRole('button', { name: 'Create account', exact: true }).click()
  await customer.getByRole('alert').filter({ hasText: 'already exists' }).waitFor()
  const memberEmail = `reader-${Date.now()}@example.com`, memberPassword = randomBytes(24).toString('hex')
  await customer.getByLabel('Email address').fill(memberEmail)
  await customer.getByLabel('Password', { exact: true }).fill(memberPassword)
  await customer.getByRole('button', { name: 'Create account', exact: true }).click()
  await customer.getByRole('heading', { name: "You're on the list." }).waitFor()
  await customer.getByRole('link', { name: 'Continue to sign in' }).click()
  await customer.getByLabel('Email address').fill(memberEmail)
  await customer.getByLabel('Password', { exact: true }).fill('incorrect-test-passphrase')
  await customer.getByRole('button', { name: 'Sign in', exact: true }).click()
  await customer.getByRole('alert').filter({ hasText: 'Email or password is incorrect.' }).waitFor()
  await customer.getByLabel('Password', { exact: true }).fill(memberPassword)
  await customer.getByRole('button', { name: 'Sign in', exact: true }).click()
  await ready(customer, '.explore-page')
  await nav(customer, 'My Bookings')
  await customer.getByRole('heading', { name: 'Good plans are ahead.' }).waitFor()
  pass('Real registration, duplicate registration, generic invalid credentials and empty private bookings')

  step = 'customer role and discovery'
  await signIn(customer, 'customer', '/admin')
  await customer.getByRole('heading', { name: 'This area is for administrators.' }).waitFor()
  assert.equal(await customer.getByRole('navigation').getByRole('link', { name: 'Admin', exact: true }).count(), 0)
  await nav(customer, 'Explore')
  await ready(customer, '.explore-page')
  const customerToken = await token('customer'), adminToken = await token('admin')
  const initial = (await api(`/api/events/${ids['DEMO-ORBIT']}`, customerToken)).data
  const programmeCount = (await api('/api/events', customerToken)).data.length
  assert.equal(await customer.getByRole('article').count(), programmeCount)
  assert.equal(await customer.getByRole('article').getByRole('button', { name: /^Book / }).count(), programmeCount)
  pass('Protected administrator route denied; actual upcoming catalogue exposes a Book control per event')

  step = 'responsive discovery and keyboard navigation'
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await customer.setViewportSize({ width, height: 1000 })
    await noOverflow(customer)
    if (width === 390) {
      await customer.getByRole('button', { name: 'Menu', exact: true }).click()
      await focused(customer.getByRole('navigation').getByRole('link', { name: 'Explore', exact: true }))
      await customer.keyboard.press('Escape')
      await focused(customer.getByRole('button', { name: 'Menu', exact: true }))
    }
    if ([390, 768, 1440].includes(width)) await screenshot(customer, `explore-${width}`)
  }
  await customer.keyboard.press('Control+Home')
  await customer.evaluate(() => document.activeElement?.blur())
  await customer.keyboard.press('Tab')
  // Browser sequential focus can retain its previous position; explicitly start at the skip link.
  await customer.getByRole('link', { name: 'Skip to content' }).focus()
  await customer.keyboard.press('Enter')
  await focused(customer.getByRole('main'))
  pass('320/360/390/768/1024/1440px no overflow; mobile menu Escape returns focus; keyboard skip reaches main')

  step = 'combined filters and dialog focus'
  const trigger = customer.getByRole('button', { name: 'All filters' })
  await trigger.click()
  const filters = customer.getByRole('dialog')
  await focused(filters.getByLabel('Event name'))
  await filters.getByRole('button', { name: 'Clear filters', exact: true }).focus()
  await customer.keyboard.press('Tab')
  await focused(filters.getByRole('button', { name: /Close Find/ }))
  await customer.keyboard.press('Shift+Tab')
  await focused(filters.getByRole('button', { name: 'Clear filters', exact: true }))
  await customer.keyboard.press('Escape')
  await focused(trigger)
  await trigger.click()
  await filters.getByLabel('Event name').fill('ORBIT')
  await filters.getByLabel('Venue', { exact: true }).fill('paper')
  await filters.getByLabel('Category', { exact: true }).fill('music')
  await filters.getByLabel('From date').fill(dateInIst(initial.event_datetime))
  await filters.getByLabel('To date').fill(dateInIst(initial.event_datetime))
  await filters.getByLabel('Minimum price (INR)').fill(initial.ticket_price)
  await filters.getByLabel('Maximum price (INR)').fill(initial.ticket_price)
  await customer.setViewportSize({ width: 390, height: 844 })
  await screenshot(customer, 'filters-390', false)
  await filters.getByRole('button', { name: 'Apply filters', exact: true }).click()
  await customer.waitForURL(url => url.searchParams.size === 7)
  await ready(customer, '.explore-page')
  assert.equal(await customer.getByRole('article').count(), 1)
  await customer.getByRole('button', { name: 'Clear filters', exact: true }).click()
  await ready(customer, '.explore-page')
  await customer.getByLabel('Search event names').fill('not-in-this-programme')
  await customer.getByRole('button', { name: 'Find', exact: true }).click()
  await customer.getByRole('heading', { name: 'No evenings match just yet.' }).waitFor()
  await customer.getByRole('button', { name: 'Clear filters', exact: true }).click()
  await ready(customer, '.explore-page')
  pass('Seven real AND filters, case-insensitive names, inclusive IST date-only range, exact prices, empty search and modal focus trap')

  step = 'customer booking and authoritative receipt'
  await event(customer, initial.id)
  await noOverflow(customer)
  await screenshot(customer, 'detail-390', false)
  await customer.getByRole('button', { name: 'Choose tickets', exact: true }).click()
  await focused(customer.getByRole('textbox', { name: 'Tickets', exact: true }))
  await screenshot(customer, 'tickets-390', false)
  await customer.getByRole('textbox', { name: 'Tickets', exact: true }).fill('1.5')
  await customer.locator('.booking-submit').click()
  await customer.getByText('Enter a positive whole number, up to 2,147,483,647.').waitFor()
  await customer.getByRole('textbox', { name: 'Tickets', exact: true }).fill('2')
  await customer.setViewportSize({ width: 1440, height: 1000 })
  await screenshot(customer, 'detail-1440')
  await customer.getByRole('button', { name: 'Book 2 tickets', exact: true }).click()
  await customer.getByRole('heading', { name: "You're going." }).waitFor()
  const bookingId = await customer.locator('.receipt-reference code').innerText()
  ownBookings.push({ id: bookingId, token: customerToken })
  const booking = (await api('/api/bookings/me', customerToken)).data.find(item => item.id === bookingId)
  assert.equal(booking.tickets, 2)
  assert.equal(booking.unit_price_snapshot, initial.ticket_price)
  assert.equal(booking.total_price, (Number(initial.ticket_price) * 2).toFixed(2))
  assert.equal((await api(`/api/events/${initial.id}`, adminToken)).data.available_seats, initial.available_seats - 2)
  await focused(customer.getByRole('heading', { name: "You're going." }))
  await screenshot(customer, 'confirmation-1440')
  await customer.setViewportSize({ width: 390, height: 844 })
  await noOverflow(customer)
  await screenshot(customer, 'confirmation-390')
  pass('Strict quantity rejection, mobile shortcut, real committed two-ticket receipt, exact historical totals and inventory decrement')

  step = 'admin price snapshot and capacity workflows'
  const admin = await (await context()).newPage()
  await signIn(admin, 'admin', '/admin')
  await ready(admin, '.admin-page')
  await screenshot(admin, 'admin-1440')
  const initialAdminRow = admin.getByRole('row').filter({ has: admin.locator(`a[href="/events/${initial.id}"]`) })
  await initialAdminRow.getByRole('link', { name: `Edit ${initial.name}`, exact: true }).click()
  await admin.getByLabel('Ticket price (INR)').waitFor()
  assert.equal(await admin.getByLabel('Event date & time (IST)').isDisabled(), true)
  await admin.getByLabel('Ticket price (INR)').fill('145.50')
  await admin.getByRole('button', { name: 'Save changes', exact: true }).click()
  await ready(admin, '.admin-page')
  await admin.getByRole('status').filter({ hasText: 'Event updated.' }).waitFor()
  await initialAdminRow.getByRole('button', { name: `Add seats to ${initial.name}`, exact: true }).click()
  await admin.getByRole('dialog').getByLabel('Seats to add').fill('3')
  await admin.getByRole('dialog').getByRole('button', { name: 'Add seats', exact: true }).click()
  await admin.getByRole('dialog').waitFor({ state: 'detached' })
  await ready(admin, '.admin-page')
  const increased = (await api(`/api/events/${initial.id}`, adminToken)).data
  assert.equal(increased.total_capacity, initial.total_capacity + 3)
  assert.equal(increased.available_seats, initial.available_seats + 1)
  await customer.getByRole('link', { name: 'View My Bookings', exact: true }).click()
  await ready(customer, '.bookings-page')
  const row = customer.getByRole('article', { name: `Booking ${bookingId}`, exact: true })
  await row.getByText('Confirmed', { exact: true }).waitFor()
  assert.ok((await row.innerText()).includes(initial.ticket_price))
  await screenshot(customer, 'bookings-390')
  await customer.setViewportSize({ width: 1440, height: 1000 })
  await screenshot(customer, 'bookings-1440')
  await cancel(customer, bookingId)
  assert.equal((await api(`/api/events/${initial.id}`, adminToken)).data.available_seats, initial.available_seats + 3)
  assert.equal(await row.getByRole('button', { name: /Cancel booking/ }).count(), 0)
  await initialAdminRow.getByRole('button', { name: `Delete ${initial.name}`, exact: true }).click()
  await focused(admin.getByRole('dialog').getByRole('button', { name: 'Keep event', exact: true }))
  await admin.getByRole('dialog').getByRole('button', { name: 'Delete event', exact: true }).click()
  await admin.getByRole('dialog').getByRole('alert').filter({ hasText: 'booking history' }).waitFor()
  await admin.getByRole('dialog').getByRole('button', { name: 'Keep event', exact: true }).click()
  assert.equal((await api(`/api/events/${initial.id}`, adminToken)).status, 200)
  pass('Admin edits price while schedule locked, atomic add-seats, preserved customer snapshot, owner cancellation/restoration and history-blocked deletion')

  step = 'administrator create edit delete and responsive forms'
  await admin.getByRole('link', { name: 'Create event' }).click()
  await admin.setViewportSize({ width: 390, height: 844 })
  await noOverflow(admin)
  const code = `QA-${Date.now()}`, name = 'A new chapter'
  await admin.getByLabel('Event code', { exact: true }).fill(code)
  await admin.getByLabel('Category', { exact: true }).fill('Literature')
  await admin.getByLabel('Event name', { exact: true }).fill(name)
  await admin.getByLabel('Venue', { exact: true }).fill('The Reading Room, Bengaluru')
  await admin.getByLabel('Description (optional)').fill('Fictional event created through the actual browser for Phase 5 verification.')
  const localDate = new Date(Date.now() + 9 * 86400000 + 19800000).toISOString().slice(0, 16)
  await admin.getByLabel('Event date & time (IST)').fill(localDate)
  await admin.getByLabel('Ticket price (INR)').fill('12.34')
  await admin.getByLabel('Initial capacity').fill('0')
  await screenshot(admin, 'create-event-390')
  await admin.setViewportSize({ width: 1440, height: 1000 })
  await screenshot(admin, 'create-event-1440')
  await admin.getByRole('button', { name: 'Create event', exact: true }).click()
  await ready(admin, '.admin-page')
  await admin.getByRole('status').filter({ hasText: 'Event created.' }).waitFor()
  const created = (await api('/api/events?scope=all', adminToken)).data.find(item => item.event_code === code)
  assert.equal(created.ticket_price, '12.34')
  assert.equal(created.available_seats, 0)
  assert.equal(Date.parse(created.event_datetime), Date.parse(`${localDate}+05:30`))
  await admin.getByRole('link', { name: `Edit ${name}`, exact: true }).click()
  await admin.getByLabel('Venue', { exact: true }).fill('Chapter House, Bengaluru')
  assert.equal(await admin.getByLabel('Initial capacity').count(), 0)
  await admin.getByRole('button', { name: 'Save changes', exact: true }).click()
  await ready(admin, '.admin-page')
  await admin.getByRole('button', { name: `Add seats to ${name}`, exact: true }).click()
  await admin.getByRole('dialog').getByLabel('Seats to add').fill('4')
  await admin.getByRole('dialog').getByRole('button', { name: 'Add seats', exact: true }).click()
  await admin.getByRole('dialog').waitFor({ state: 'detached' })
  await ready(admin, '.admin-page')
  assert.equal((await api(`/api/events/${created.id}`, adminToken)).data.available_seats, 4)
  await admin.getByRole('button', { name: `Delete ${name}`, exact: true }).click()
  await admin.getByRole('dialog').getByRole('button', { name: 'Delete event', exact: true }).click()
  await admin.getByRole('dialog').waitFor({ state: 'detached' })
  await ready(admin, '.admin-page')
  assert.equal((await api(`/api/events/${created.id}`, adminToken)).status, 404)
  await admin.setViewportSize({ width: 390, height: 844 })
  await noOverflow(admin)
  await screenshot(admin, 'admin-390')
  pass('Real admin creation with explicit IST and exact decimal, zero capacity, partial editing, add-seats and successful 204 deletion; mobile forms/table')

  step = 'real concurrent availability change'
  await nav(customer, 'Explore')
  await ready(customer, '.explore-page')
  await event(customer, ids['DEMO-LAST'])
  const last = await api(`/api/events/${ids['DEMO-LAST']}/book`, adminToken, 'POST', { tickets: 1 })
  if (last.status === 201) ownBookings.push({ id: last.data.id, token: adminToken })
  assert.equal(last.status, 201)
  await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await customer.getByRole('alert').filter({ hasText: 'Availability changed.' }).waitFor()
  await customer.getByText('Sold out', { exact: true }).waitFor()
  assert.equal(await customer.getByRole('button', { name: 'Booking unavailable', exact: true }).isDisabled(), true)
  assert.equal((await api(`/api/events/${ids['DEMO-LAST']}`, adminToken)).data.available_seats, 0)
  assert.equal((await api(`/api/bookings/${last.data.id}/cancel`, adminToken, 'POST')).status, 200)
  pass('Another real connection takes last seat; browser handles actual 409, refreshes to sold-out and never displays false confirmation')

  step = 'uncertain response after actual commit'
  await nav(customer, 'Explore')
  await ready(customer, '.explore-page')
  await event(customer, initial.id)
  const beforeUnknown = (await api('/api/bookings/me', customerToken)).data
  let posts = 0
  await customer.route(`**/api/events/${initial.id}/book`, async route => {
    posts++
    const committed = await route.fetch()
    assert.equal(committed.status(), 201)
    ownBookings.push({ id: (await committed.json()).id, token: customerToken })
    await route.abort('failed') // Deliberately lose only the response, after the real backend commits.
  })
  await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).click()
  await customer.getByRole('alert').filter({ hasText: 'Your booking outcome is uncertain.' }).waitFor()
  assert.equal(await customer.getByRole('button', { name: 'Book 1 ticket', exact: true }).isDisabled(), true)
  const afterUnknown = (await api('/api/bookings/me', customerToken)).data
  const recovered = afterUnknown.filter(item => !beforeUnknown.some(previous => previous.id === item.id))
  assert.equal(recovered.length, 1)
  assert.equal(posts, 1)
  await customer.unroute(`**/api/events/${initial.id}/book`)
  await customer.getByRole('link', { name: 'Check My Bookings', exact: true }).click()
  await ready(customer, '.bookings-page')
  await cancel(customer, recovered[0].id)
  assert.equal(posts, 1)
  assert.equal((await api(`/api/events/${initial.id}`, adminToken)).data.available_seats, initial.available_seats + 3)
  assert.equal((await api(`/api/events/${initial.id}`, adminToken, 'PUT', { ticket_price: initial.ticket_price })).status, 200)
  pass('Response lost AFTER real booking commit: exactly one booking, no replay, safe GET recovery and owner cancellation restore accounting')

  step = 'read loading and failure recovery'
  let releaseRead
  const held = new Promise(resolvePromise => { releaseRead = resolvePromise })
  await customer.route('**/api/events', async route => { await held; await route.abort('failed') })
  await nav(customer, 'Explore')
  await customer.getByRole('status').filter({ hasText: 'Loading the programme' }).waitFor()
  releaseRead()
  await customer.getByRole('alert').filter({ hasText: 'We could not reach Evently.' }).waitFor()
  await customer.unroute('**/api/events')
  await customer.getByRole('button', { name: 'Try again', exact: true }).click()
  await ready(customer, '.explore-page')
  assert.equal(await customer.getByRole('article').count(), programmeCount)
  pass('Deterministically held read shows loading; injected network failure offers safe retry returning real persisted catalogue')

  step = 'contrast reduced motion and session expiry'
  const contrast = await customer.evaluate(() => {
    const luminance = rgb => rgb.map(value => { const channel = value / 255; return channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4 }).reduce((sum, value, index) => sum + value * [.2126, .7152, .0722][index], 0)
    const colors = value => value.match(/[\d.]+/g)?.map(Number) ?? []
    const entries = []
    for (const element of document.querySelectorAll('h1,h2,p,label,a,button')) {
      if (!element.checkVisibility() || getComputedStyle(element).opacity !== '1' || element.disabled || !element.textContent.trim()) continue
      let ancestor = element, background
      while (ancestor) { const rgba = colors(getComputedStyle(ancestor).backgroundColor); if (rgba.length === 3 || rgba[3] === 1) { background = rgba.slice(0, 3); break }; ancestor = ancestor.parentElement }
      if (!background) continue
      const ink = luminance(colors(getComputedStyle(element).color).slice(0, 3)), paper = luminance(background)
      entries.push({ tag: element.tagName, ratio: (Math.max(ink, paper) + .05) / (Math.min(ink, paper) + .05) })
    }
    return { minimum: Math.min(...entries.map(item => item.ratio)), count: entries.length, reduced: matchMedia('(prefers-reduced-motion: reduce)').matches }
  })
  assert.ok(contrast.minimum >= 4.5, `Rendered contrast ${contrast.minimum.toFixed(2)}`)
  assert.equal(contrast.reduced, true)
  assert.deepEqual(await customer.evaluate(() => ({ local: localStorage.length, session: sessionStorage.length })), { local: 0, session: 0 })
  pass(`Rendered visible text/control contrast ${contrast.minimum.toFixed(2)}:1 minimum across ${contrast.count} samples; reduced motion; no token in web storage`)
  const timed = await (await context()).newPage()
  await timed.clock.install()
  await signIn(timed, 'customer')
  await ready(timed, '.explore-page')
  await timed.clock.fastForward(30 * 60 * 1000 + 1000)
  await timed.getByLabel('Email address').waitFor()
  await timed.getByRole('alert').filter({ hasText: 'Your session expired.' }).waitFor()
  await customer.reload()
  await customer.getByRole('navigation', { name: 'Main navigation' }).waitFor()
  await customer.getByRole('button', { name: 'Sign out', exact: true }).click()
  await customer.getByLabel('Email address').waitFor()
  await customer.setViewportSize({ width: 390, height: 844 })
  await screenshot(customer, 'login-390')
  pass('Browser clock session expiry redirects to sign-in; normal reload restores the cookie session and explicit logout clears it')
  assert.deepEqual(exceptions, [])
  console.log(`PASS: ${checks} product groups; Edge ${browser.version()}; zero uncaught browser exceptions; real PostgreSQL/FastAPI mutations verified.`)
} catch (error) {
  // Do not print request bodies, credentials, tokens or arbitrary page text on failure.
  console.error(`FAIL at ${step}: ${error.name}; ${error instanceof assert.AssertionError ? error.message : 'browser action failed (sensitive details withheld)'}`)
  process.exitCode = 1
  for (const [index, value] of contexts.entries()) for (const page of value.pages()) await screenshot(page, `failure-${index}`).catch(() => {})
} finally {
  try {
    for (const booking of ownBookings) assert.ok([200, 409].includes((await api(`/api/bookings/${booking.id}/cancel`, booking.token, 'POST')).status))
  } finally {
    await Promise.all(contexts.map(value => value.close()))
    await browser.close()
  }
}
