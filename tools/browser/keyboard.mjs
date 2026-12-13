import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
import { chromium } from 'playwright'

const root = fileURLToPath(new URL('../../', import.meta.url))
const credentials = JSON.parse(await readFile(resolve(root, '.verification/phase5-browser-credentials.json'), 'utf8'))
const ids = JSON.parse(await readFile(resolve(root, '.verification/phase5-demo-events.json'), 'utf8'))
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const context = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' })
const page = await context.newPage()
const exceptions = []
page.on('pageerror', error => exceptions.push(error.name))
let step = 'customer keyboard sign-in'

// Move by real Tab events, without locator.focus(), clicks or scripted DOM navigation.
async function tabTo(locator) {
  await locator.waitFor()
  for (let index = 0; index < 120; index++) {
    if (await locator.evaluate(element => element === document.activeElement)) return
    await page.keyboard.press('Tab')
  }
  throw new Error('Control unreachable by keyboard')
}
async function activate(locator) { await tabTo(locator); await page.keyboard.press('Enter') }
async function input(locator, value) { await tabTo(locator); await page.keyboard.press('Control+A'); await page.keyboard.insertText(value) }
async function signIn(role, next) {
  if (await page.locator('#site-navigation').count()) {
    const menu = page.getByRole('button', { name: 'Menu', exact: true })
    if (await menu.isVisible()) await activate(menu)
    await activate(page.getByRole('button', { name: 'Sign out', exact: true }))
    await page.getByLabel('Email address').waitFor()
  }
  await page.goto(`http://localhost:5173/login?next=${encodeURIComponent(next)}`)
  await input(page.getByLabel('Email address'), credentials[`${role}Email`])
  await input(page.getByLabel('Password', { exact: true }), credentials[`${role}Password`])
  await activate(page.getByRole('button', { name: 'Sign in', exact: true }))
}
try {
  await signIn('customer', `/events/${ids['DEMO-CLAY']}#tickets`)
  await input(page.getByRole('textbox', { name: 'Tickets', exact: true }), '1')
  await activate(page.getByRole('button', { name: 'Book 1 ticket', exact: true }))
  await page.getByRole('heading', { name: "You're going." }).waitFor()
  const bookingId = await page.locator('.receipt-reference code').innerText()
  console.log('PASS: keyboard-only sign-in, bookmarked detail, quantity and real booking confirmation')
  step = 'keyboard owner cancellation'
  await activate(page.getByRole('link', { name: 'View My Bookings', exact: true }))
  const row = page.getByRole('article', { name: `Booking ${bookingId}`, exact: true })
  await activate(row.getByRole('button', { name: `Cancel booking ${bookingId}`, exact: true }))
  await activate(page.getByRole('dialog').getByRole('button', { name: 'Cancel booking', exact: true }))
  await row.getByText('Cancelled', { exact: true }).waitFor()
  console.log('PASS: keyboard-only owner cancellation preserves cancelled history and acknowledges success')
  step = 'keyboard administrator metadata and inventory'
  await signIn('admin', '/admin')
  await page.locator('.admin-page[aria-busy="false"]').waitFor()
  await activate(page.getByRole('link', { name: 'Edit Clay & conversation', exact: true }))
  const description = page.getByLabel('Description (optional)')
  await description.waitFor()
  const original = await description.inputValue()
  await input(description, `${original}\nProgramme details verified.`)
  await activate(page.getByRole('button', { name: 'Save changes', exact: true }))
  await page.getByRole('status').filter({ hasText: 'Event updated.' }).waitFor()
  await page.locator('.admin-page[aria-busy="false"]').waitFor()
  await activate(page.getByRole('button', { name: 'Add seats to Clay & conversation', exact: true }))
  await input(page.getByRole('dialog').getByLabel('Seats to add'), '1')
  await activate(page.getByRole('dialog').getByRole('button', { name: 'Add seats', exact: true }))
  await page.getByRole('dialog').waitFor({ state: 'detached' })
  await page.getByRole('status').filter({ hasText: 'Seats added.' }).waitFor()
  await page.locator('.admin-page[aria-busy="false"]').waitFor()
  await activate(page.getByRole('button', { name: 'Delete Clay & conversation', exact: true }))
  await activate(page.getByRole('dialog').getByRole('button', { name: 'Delete event', exact: true }))
  await page.getByRole('dialog').getByRole('alert').filter({ hasText: 'booking history' }).waitFor()
  await page.keyboard.press('Escape')
  assert.equal(await page.getByRole('button', { name: 'Delete Clay & conversation', exact: true }).evaluate(element => element === document.activeElement), true)
  // Restore the descriptive demo copy through the same keyboard-operated form.
  await activate(page.getByRole('link', { name: 'Edit Clay & conversation', exact: true }))
  await input(page.getByLabel('Description (optional)'), original)
  await activate(page.getByRole('button', { name: 'Save changes', exact: true }))
  await page.getByRole('status').filter({ hasText: 'Event updated.' }).waitFor()
  assert.deepEqual(exceptions, [])
  console.log('PASS: keyboard-only admin edit, add seats and refused history deletion; Escape returns focus; zero browser exceptions')
} catch (error) {
  console.error(`FAIL: ${step}: ${error.name}; sensitive action details withheld`)
  process.exitCode = 1
} finally { await context.close(); await browser.close() }
