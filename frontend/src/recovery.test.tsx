// R09/R10 T50-T57: navigation, focus, uncertain outcomes and live eligibility.
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { BOOKING, EVENT, failure, json, login, mockApi, route } from './test-fixtures'

beforeEach(() => { route('/login'); vi.stubGlobal('fetch', mockApi()) })

describe('product recovery boundaries', () => {
  it('treats unknown routes as not found rather than presenting an unrelated catalogue', async () => {
    render(<App />); await login(); act(() => route('/not-in-the-programme'))
    expect(await screen.findByRole('heading', { name: "That page isn't in the programme." })).toBeVisible()
    expect(screen.getByRole('link', { name: 'Back to Explore' })).toHaveAttribute('href', '/events')
  })

  it('moves focus to cancellation success after the original cancel control disappears', async () => {
    let cancelled = false
    vi.stubGlobal('fetch', mockApi(path => {
      if (path.endsWith('/cancel')) { cancelled = true; return json({ ...BOOKING, status: 'cancelled', cancelled_at: BOOKING.booked_at }) }
      if (path === '/api/bookings/me') return json([{ ...BOOKING, status: cancelled ? 'cancelled' : 'confirmed', cancelled_at: cancelled ? BOOKING.booked_at : null }])
    }))
    render(<App />); const user = await login(); act(() => route('/bookings'))
    await user.click(await screen.findByRole('button', { name: `Cancel booking ${BOOKING.id}` }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel booking' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(await screen.findByRole('status')).toHaveFocus()
  })

  it('offers a safe detail read retry without submitting a booking', async () => {
    let failed = true
    vi.stubGlobal('fetch', mockApi(path => path === `/api/events/${EVENT.id}` && failed ? failure('TEMPORARILY_UNAVAILABLE', 503) : undefined))
    render(<App />); const user = await login(); act(() => route(`/events/${EVENT.id}`))
    await screen.findByRole('alert')
    failed = false
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: EVENT.name })).toBeVisible()
    expect(vi.mocked(fetch).mock.calls.some(([path]) => String(path).endsWith('/book'))).toBe(false)
  })

  it('offers a mobile ticket shortcut that focuses selection instead of booking unseen tickets', async () => {
    render(<App />); const user = await login(); act(() => route(`/events/${EVENT.id}`))
    await screen.findByRole('heading', { name: EVENT.name })
    await user.click(screen.getByRole('button', { name: 'Choose tickets' }))
    expect(screen.getByRole('textbox', { name: 'Tickets' })).toHaveFocus()
    expect(vi.mocked(fetch).mock.calls.some(([path]) => String(path).endsWith('/book'))).toBe(false)
  })

  it('returns to a safe bookmarked event after sign in', async () => {
    route(`/login?next=${encodeURIComponent(`/events/${EVENT.id}`)}`)
    render(<App />); await login()
    expect(await screen.findByRole('heading', { name: EVENT.name })).toBeVisible()
    expect(window.location.pathname).toBe(`/events/${EVENT.id}`)
  })

  it('clears authentication when the catalogue itself returns 401', async () => {
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? failure('UNAUTHENTICATED', 401) : undefined))
    render(<App />)
    const user = await import('@testing-library/user-event')
    const typing = user.default.setup()
    await typing.type(await screen.findByLabelText('Email address'), 'asha@example.com')
    await typing.type(screen.getByLabelText('Password', { exact: true }), 'test-only-passphrase')
    await typing.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Your session expired.')
    expect(screen.getByLabelText('Email address')).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Sign out' })).not.toBeInTheDocument()
  })

  it('never replays an uncertain cancellation and offers a read-only recovery', async () => {
    vi.stubGlobal('fetch', mockApi(path => path === '/api/bookings/me' ? json([BOOKING]) : path.endsWith('/cancel') ? Promise.reject(new TypeError('private-network')) : undefined))
    render(<App />); const user = await login(); act(() => route('/bookings'))
    await user.click(await screen.findByRole('button', { name: `Cancel booking ${BOOKING.id}` }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel booking' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('cancellation outcome is uncertain')
    expect(screen.getByRole('button', { name: 'Cancel booking' })).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Reload bookings' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(vi.mocked(fetch).mock.calls.filter(([path]) => String(path).endsWith('/cancel'))).toHaveLength(1)
  })

  it('rechecks cancellation eligibility while the confirmation dialog remains open', async () => {
    vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
    const start = new Date(Date.now() + 1500).toISOString()
    vi.stubGlobal('fetch', mockApi(path => path === '/api/bookings/me' ? json([{ ...BOOKING, event: { ...BOOKING.event, event_datetime: start } }]) : undefined))
    render(<App />); const user = await login(); act(() => route('/bookings'))
    await user.click(await screen.findByRole('button', { name: `Cancel booking ${BOOKING.id}` }))
    act(() => vi.advanceTimersByTime(2000))
    expect(screen.getByRole('button', { name: 'Cancel booking' })).toBeDisabled()
    expect(screen.getByRole('alert')).toHaveTextContent('Cancellation is no longer available')
  })

  it('renders event text as text and does not interpret markup', async () => {
    const name = '<img src=x onerror=alert(1)>'
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? json([{ ...EVENT, name }]) : undefined))
    render(<App />); await login()
    expect(await screen.findByRole('article', { name })).toBeVisible()
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
  })

  it('treats a malformed success response as an uncertain booking rather than showing false success', async () => {
    vi.stubGlobal('fetch', mockApi(path => path.endsWith('/book') ? json({ ...BOOKING, total_price: '0.00' }, 201) : undefined))
    render(<App />); const user = await login(); act(() => route(`/events/${EVENT.id}`))
    await user.click(await screen.findByRole('button', { name: 'Book 1 ticket' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Your booking outcome is uncertain.')
    expect(screen.queryByRole('heading', { name: "You're going." })).not.toBeInTheDocument()
    fireEvent.submit(screen.getByRole('textbox', { name: 'Tickets' }).closest('form')!)
    expect(vi.mocked(fetch).mock.calls.filter(([path]) => String(path).endsWith('/book'))).toHaveLength(1)
  })
})
