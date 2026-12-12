// R06-R10 T52-T54: server-confirmed tickets, recovery and owner cancellation.
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { BOOKING, EVENT, failure, json, login, mockApi, route } from './test-fixtures'

beforeEach(() => { route('/login'); vi.stubGlobal('fetch', mockApi()) })
async function detail() {
  render(<App />)
  const user = await login()
  act(() => route(`/events/${EVENT.id}`))
  await screen.findByRole('heading', { level: 1, name: EVENT.name })
  return user
}
const bookingCalls = () => vi.mocked(fetch).mock.calls.filter(([path]) => String(path).endsWith('/book'))

describe('booking tickets', () => {
  it('books only an integer quantity and displays the server-confirmed price snapshot and total', async () => {
    vi.stubGlobal('fetch', mockApi(path => path.endsWith('/book') ? json({ ...BOOKING, tickets: 3, unit_price_snapshot: '12.25', total_price: '36.75' }, 201) : undefined))
    const user = await detail()
    const quantity = screen.getByRole('textbox', { name: 'Tickets' })
    await user.clear(quantity); await user.type(quantity, '3')
    expect(screen.getByText('₹376.50')).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Book 3 tickets' }))
    expect(await screen.findByRole('heading', { name: "You're going." })).toBeVisible()
    expect(screen.getByText('₹36.75')).toBeVisible()
    expect(screen.getByText('₹12.25')).toBeVisible()
    expect(screen.getByText(BOOKING.id)).toBeVisible()
    expect(JSON.parse(String(bookingCalls()[0]![1]?.body))).toEqual({ tickets: 3 })
    expect(screen.getByText('No payment has been processed.')).toBeVisible()
  })

  it.each(['0', '-1', '1.5', '2e0', '2147483648'])('rejects invalid quantity %s without sending a booking', async value => {
    const user = await detail()
    const quantity = screen.getByRole('textbox', { name: 'Tickets' })
    await user.clear(quantity); await user.type(quantity, value)
    fireEvent.submit(quantity.closest('form')!)
    expect(await screen.findByText('Enter a positive whole number, up to 2,147,483,647.')).toBeVisible()
    expect(quantity).toHaveFocus()
    expect(bookingCalls()).toHaveLength(0)
  })

  it('guards pending submission and does not claim confirmation before success', async () => {
    let resolve!: (value: Response) => void
    const pending = new Promise<Response>(done => { resolve = done })
    vi.stubGlobal('fetch', mockApi(path => path.endsWith('/book') ? pending : undefined))
    const user = await detail()
    await user.click(screen.getByRole('button', { name: 'Book 1 ticket' }))
    expect(screen.getByRole('button', { name: 'Confirming…' })).toBeDisabled()
    fireEvent.submit(screen.getByRole('textbox', { name: 'Tickets' }).closest('form')!)
    expect(bookingCalls()).toHaveLength(1)
    expect(screen.queryByRole('heading', { name: "You're going." })).not.toBeInTheDocument()
    await act(async () => { resolve(json({ ...BOOKING, tickets: 1, total_price: '125.50' }, 201)) })
    expect(await screen.findByRole('heading', { name: "You're going." })).toBeVisible()
  })

  it('refreshes inventory after a seat conflict while preserving the requested quantity', async () => {
    let changed = false
    vi.stubGlobal('fetch', mockApi(path => {
      if (path.endsWith('/book')) { changed = true; return failure('INSUFFICIENT_SEATS') }
      if (path === `/api/events/${EVENT.id}`) return json({ ...EVENT, available_seats: changed ? 0 : 10 })
    }))
    const user = await detail()
    await user.click(screen.getByRole('button', { name: 'Increase tickets' }))
    await user.click(screen.getByRole('button', { name: 'Book 2 tickets' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Availability changed')
    await waitFor(() => expect(screen.getByText('Sold out')).toBeVisible())
    expect(screen.getByRole('textbox', { name: 'Tickets' })).toHaveValue('2')
    expect(screen.getByRole('button', { name: 'Booking unavailable' })).toBeDisabled()
    expect(bookingCalls()).toHaveLength(1)
  })

  it('does not replay an uncertain booking and points to My Bookings', async () => {
    vi.stubGlobal('fetch', mockApi(path => path.endsWith('/book') ? Promise.reject(new TypeError('private-transport')) : undefined))
    const user = await detail()
    await user.click(screen.getByRole('button', { name: 'Book 1 ticket' }))
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Your booking outcome is uncertain.')
    expect(within(alert).getByRole('link', { name: 'Check My Bookings' })).toHaveAttribute('href', '/bookings')
    fireEvent.submit(screen.getByRole('textbox', { name: 'Tickets' }).closest('form')!)
    expect(bookingCalls()).toHaveLength(1)
    expect(alert).not.toHaveTextContent('private-transport')
  })
})

describe('my bookings and cancellation', () => {
  it('renders both statuses with historical server totals and no cancellation for past/cancelled entries', async () => {
    vi.stubGlobal('fetch', mockApi(path => path === '/api/bookings/me' ? json([BOOKING,
      { ...BOOKING, id: '00000000-0000-0000-0000-000000000202', status: 'cancelled', cancelled_at: BOOKING.booked_at },
      { ...BOOKING, id: '00000000-0000-0000-0000-000000000203', event: { ...BOOKING.event, event_datetime: '2020-01-01T00:00:00Z' } },
    ]) : undefined))
    render(<App />); await login(); act(() => route('/bookings'))
    expect(await screen.findByRole('heading', { name: 'My Bookings' })).toBeVisible()
    await screen.findByRole('button', { name: `Cancel booking ${BOOKING.id}` })
    expect(screen.getAllByText('₹251.00')).toHaveLength(3)
    expect(screen.getAllByRole('button', { name: /^Cancel booking / })).toHaveLength(1)
    expect(screen.getByText(/Event details may change/)).toBeVisible()
  })

  it('cancels after explicit confirmation, defaults focus to keeping the booking, and refreshes history', async () => {
    let cancelled = false
    vi.stubGlobal('fetch', mockApi(path => {
      if (path.endsWith('/cancel')) { cancelled = true; return json({ ...BOOKING, status: 'cancelled', cancelled_at: BOOKING.booked_at }) }
      if (path === '/api/bookings/me') return json([{ ...BOOKING, status: cancelled ? 'cancelled' : 'confirmed', cancelled_at: cancelled ? BOOKING.booked_at : null }])
    }))
    render(<App />); const user = await login(); act(() => route('/bookings'))
    await user.click(await screen.findByRole('button', { name: `Cancel booking ${BOOKING.id}` }))
    const dialog = screen.getByRole('dialog', { name: 'Cancel this booking?' })
    expect(within(dialog).getByRole('button', { name: 'Keep booking' })).toHaveFocus()
    expect(within(dialog).getByText(/2 tickets/)).toBeVisible()
    await user.click(within(dialog).getByRole('button', { name: 'Cancel booking' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Booking cancelled.')
    await waitFor(() => expect(screen.queryByRole('button', { name: `Cancel booking ${BOOKING.id}` })).not.toBeInTheDocument())
    expect(vi.mocked(fetch).mock.calls.filter(([path]) => String(path).endsWith('/cancel'))).toHaveLength(1)
  })

  it('handles a cancellation race by refreshing the retained cancelled record', async () => {
    let cancelled = false
    vi.stubGlobal('fetch', mockApi(path => {
      if (path.endsWith('/cancel')) { cancelled = true; return failure('ALREADY_CANCELLED') }
      if (path === '/api/bookings/me') return json([{ ...BOOKING, status: cancelled ? 'cancelled' : 'confirmed', cancelled_at: cancelled ? BOOKING.booked_at : null }])
    }))
    render(<App />); const user = await login(); act(() => route('/bookings'))
    await user.click(await screen.findByRole('button', { name: `Cancel booking ${BOOKING.id}` }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel booking' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('already been cancelled')
    await waitFor(() => expect(screen.queryByRole('button', { name: `Cancel booking ${BOOKING.id}` })).not.toBeInTheDocument())
    expect(screen.getByText('Cancelled')).toBeVisible()
  })

  it('shows an honest empty history with a real link to discovery', async () => {
    render(<App />); await login(); act(() => route('/bookings'))
    expect(await screen.findByRole('heading', { name: 'Good plans are ahead.' })).toBeVisible()
    expect(screen.getByRole('link', { name: 'Find an evening' })).toHaveAttribute('href', '/events')
  })
})
