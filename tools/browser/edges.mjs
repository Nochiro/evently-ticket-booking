import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'

// Focused real-browser boundaries. Only this run's unbooked event is removed.
const root = fileURLToPath(new URL('../../', import.meta.url))
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
const base = 'http://localhost:5173'
async function api(path, token, method = 'GET', body) {
  const response = await fetch(base + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) })
  return { status: response.status, data: response.status === 204 ? null : await response.json() }
}
const login = await api('/api/auth/login', null, 'POST', { email: credentials.adminEmail, password: credentials.adminPassword })
assert.equal(login.status, 200)
const token = login.data.access_token
const fixture = await api('/api/events', token, 'POST', {
  event_code: `EDGE-${Date.now()}`, name: 'W'.repeat(160), venue: 'V'.repeat(200), category: 'C'.repeat(60),
  description: 'D'.repeat(5000), event_datetime: new Date(Date.now() + 120000).toISOString(), ticket_price: '99999999.99', available_seats: 2147483647,
})
assert.equal(fixture.status, 201)
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const context = await browser.newContext({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' })
const page = await context.newPage()
const errors = []
page.on('pageerror', error => errors.push(error.name))
let step = 'long catalogue metadata at 320px'
try {
  await page.clock.install()
  await page.goto(`${base}/login`)
  await page.getByLabel('Email address').fill(credentials.adminEmail)
  await page.getByLabel('Password', { exact: true }).fill(credentials.adminPassword)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.locator('.explore-page[aria-busy="false"]').waitFor()
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, step)
  console.log('PASS: maximum-length unbroken name/venue/category and maximum price/capacity reflow at 320px')
  step = 'mobile ticket focus visibility'
  await page.locator(`a[href="/events/${fixture.data.id}"]`).click()
  await page.getByRole('textbox', { name: 'Tickets', exact: true }).waitFor()
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'long detail metadata at 320px')
  await page.getByRole('button', { name: 'Choose tickets', exact: true }).click()
  const quantity = page.getByRole('textbox', { name: 'Tickets', exact: true })
  assert.equal(await quantity.evaluate(element => element === document.activeElement), true)
  const fieldBox = await quantity.boundingBox(), barBox = await page.locator('.mobile-booking-bar').boundingBox()
  assert.ok(fieldBox.y >= 0 && fieldBox.y + fieldBox.height < barBox.y, 'focused quantity remains above fixed shortcut')
  const book = page.locator('.booking-submit')
  await book.focus()
  const bookBox = await book.boundingBox()
  assert.ok(bookBox.y >= 0 && bookBox.y + bookBox.height < barBox.y, 'focused final booking button remains above fixed shortcut')
  const controls = await page.locator('.quantity-step,.booking-submit,.mobile-booking-bar button').evaluateAll(elements => elements.map(element => ({ width: element.getBoundingClientRect().width, height: element.getBoundingClientRect().height })))
  assert.ok(controls.every(control => control.width >= 44 && control.height >= 44))
  console.log('PASS: quantity and final booking focus clear the mobile fixed shortcut; primary/step controls meet 44px')
  step = 'started while detail remains open'
  await page.clock.fastForward(121000)
  await page.getByText('This event has started', { exact: true }).waitFor()
  assert.equal(await page.getByRole('button', { name: 'Booking unavailable', exact: true }).isDisabled(), true)
  assert.equal(await page.getByRole('button', { name: 'Choose tickets', exact: true }).isDisabled(), true)
  await page.getByRole('link', { name: 'Back to the programme' }).click()
  await page.locator('.explore-page[aria-busy="false"]').waitFor()
  assert.equal(await page.getByRole('button', { name: `Book ${fixture.data.name}`, exact: true }).isDisabled(), true)
  console.log('PASS: browser-clock start transition disables detail and catalogue booking without page reload (server time unchanged)')
  step = 'mobile administrator form reflow'
  await page.getByRole('button', { name: 'Menu', exact: true }).click()
  await page.getByRole('navigation').getByRole('link', { name: 'Admin', exact: true }).click()
  await page.locator('.admin-page[aria-busy="false"]').waitFor()
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'long administrator table at 320px')
  await page.getByRole('link', { name: 'Create event' }).click()
  await page.getByLabel('Initial capacity').waitFor()
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'administrator form at 320px')
  step = 'mobile modal gutters'
  await page.getByRole('button', { name: 'Menu', exact: true }).click()
  await page.getByRole('navigation').getByRole('link', { name: 'Explore', exact: true }).click()
  await page.locator('.explore-page[aria-busy="false"]').waitFor()
  await page.getByRole('button', { name: 'All filters' }).click()
  const dialogBox = await page.getByRole('dialog').boundingBox()
  assert.ok(dialogBox.x >= 12 && dialogBox.x + dialogBox.width <= 308, 'modal keeps both 12px mobile gutters')
  assert.equal(await page.getByRole('dialog').getByLabel('Event name').evaluate(element => element === document.activeElement), true)
  await page.keyboard.press('Escape')
  assert.deepEqual(errors, [])
  console.log('PASS: 320 CSS px administrator table/form reflow, centred modal gutters and initial focus; zero browser exceptions')
} catch (error) {
  console.error(`FAIL: ${step}: ${error instanceof assert.AssertionError ? error.message : error.name}`)
  process.exitCode = 1
} finally {
  await context.close()
  await browser.close()
  assert.equal((await api(`/api/events/${fixture.data.id}`, token, 'DELETE')).status, 204)
}
