import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
import { chromium } from 'playwright'

// Uses an existing Edge installation; no global tool or browser install.
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const context = await browser.newContext({ reducedMotion: 'reduce' })
const page = await context.newPage()
const failures = []
page.on('pageerror', error => failures.push(error.message))
await mkdir('../../screenshots/phase-1', { recursive: true })
try {
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    const response = await page.goto('http://localhost:5173')
    assert.equal(response.status(), 200)
    await page.getByRole('heading', { level: 1 }).waitFor()
    assert.equal(await page.getByRole('main').count(), 1)
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
    await page.keyboard.press('Tab')
    assert.equal(await page.getByRole('link', { name: 'Skip to content' }).evaluate(el => el === document.activeElement), true)
    await page.keyboard.press('Enter')
    assert.equal(await page.getByRole('main').evaluate(el => el === document.activeElement), true)
    await page.screenshot({ path: `../../screenshots/phase-1/shell-${width}.png`, fullPage: true })
    console.log(`${width}px: heading, landmarks, no overflow, keyboard skip and screenshot PASS`)
  }
  const response = await page.request.get('http://localhost:5173/health/ready')
  assert.equal(response.status(), 200)
  assert.deepEqual(await response.json(), { status: 'ready' })
  const rendered = await page.evaluate(() => ({
    background: getComputedStyle(document.documentElement).backgroundColor,
    colors: [...document.querySelectorAll('p, h1, h2, .wordmark')].map(el => getComputedStyle(el).color),
    reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
    transition: getComputedStyle(document.querySelector('main')).transitionProperty,
  }))
  const luminance = color => {
    const rgb = color.match(/[\d.]+/g).slice(0, 3).map(Number).map(value => {
      const channel = value / 255
      return channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4
    })
    return rgb[0] * .2126 + rgb[1] * .7152 + rgb[2] * .0722
  }
  const background = luminance(rendered.background)
  const ratios = rendered.colors.map(color => {
    const foreground = luminance(color)
    return (Math.max(background, foreground) + .05) / (Math.min(background, foreground) + .05)
  })
  assert.ok(Math.min(...ratios) >= 4.5)
  assert.equal(rendered.reducedMotion, true)
  assert.equal(rendered.transition, 'none')
  assert.deepEqual(failures, [])
  console.log(`Rendered text contrast minimum ${Math.min(...ratios).toFixed(2)}:1 and reduced motion PASS`)
  console.log(`Edge ${browser.version()}: Vite proxy and no browser exceptions PASS`)
} finally {
  await context.close()
  await browser.close()
}
