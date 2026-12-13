// R04/R09 T55: trusted admin guards and functional metadata/inventory workflows.
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { EVENT, failure, json, SESSION, login, mockApi, route, USER } from './test-fixtures'

const ADMIN = { ...USER, role: 'admin' }
function adminApi(override?: Parameters<typeof mockApi>[0]) {
  return mockApi((path, init) => {
    const result = override?.(path, init)
    if (result) return result
    if (path === '/api/auth/session' && init.method === 'POST') return json({ ...SESSION, user: ADMIN })
    if (path === '/api/auth/session' && vi.mocked(fetch).mock.calls.some(([, previous]) => previous?.method === 'POST')) return json({ ...SESSION, user: ADMIN })
    if (path === '/api/events?scope=all') return json([EVENT])
  })
}
beforeEach(() => { route('/login'); vi.stubGlobal('fetch', adminApi()) })
async function open(path = '/admin') {
  render(<App />); const user = await login(); act(() => route(path)); return user
}
async function createFields(user: Awaited<ReturnType<typeof login>>) {
  await user.type(screen.getByLabelText('Event code'), 'new-demo')
  await user.type(screen.getByLabelText('Event name'), 'An original new evening')
  await user.type(screen.getByLabelText('Venue'), 'Paper Hall')
  await user.type(screen.getByLabelText('Category'), 'Music')
  fireEvent.change(screen.getByLabelText('Event date & time (IST)'), { target: { value: '2035-01-03T18:00' } })
  await user.type(screen.getByLabelText('Ticket price (INR)'), '25.50')
  await user.type(screen.getByLabelText('Initial capacity'), '0')
}

describe('programme administration', () => {
  it('configures a reserved layout and derives its capacity before creating the event', async () => {
    vi.stubGlobal('fetch', adminApi((path, init) => path === '/api/events' && init.method === 'POST' ? json({ ...EVENT, event_code: 'NEW-DEMO', seating_mode: 'reserved', seat_columns: 4, available_seats: 12, total_capacity: 12 }, 201) : undefined))
    const user = await open('/admin/new')
    await screen.findByRole('heading', { name: 'Put something good on the calendar.' })
    await createFields(user)
    await user.selectOptions(screen.getByLabelText('Booking mode'), 'reserved')
    await user.clear(screen.getByLabelText('Rows')); await user.type(screen.getByLabelText('Rows'), '3')
    await user.clear(screen.getByLabelText('Seats per row')); await user.type(screen.getByLabelText('Seats per row'), '4')
    expect(screen.getByText('12 numbered seats · A1 onwards')).toBeVisible()
    expect(screen.queryByLabelText('Initial capacity')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Create event' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Event created.')
    const call = vi.mocked(fetch).mock.calls.find(([path, init]) => path === '/api/events' && init?.method === 'POST')!
    expect(JSON.parse(String(call[1]?.body))).toMatchObject({ seating_mode: 'reserved', seating_layout: { rows: 3, columns: 4 }, available_seats: 12 })
  })

  it('loads the real all-events catalogue and exposes practical actions without fake metrics', async () => {
    await open()
    expect(await screen.findByRole('heading', { name: 'Programme desk' })).toBeVisible()
    const row = await screen.findByRole('row', { name: new RegExp(EVENT.name) })
    expect(within(row).getByRole('link', { name: `Edit ${EVENT.name}` })).toHaveAttribute('href', `/admin/${EVENT.id}/edit`)
    expect(within(row).getByRole('button', { name: `Add seats to ${EVENT.name}` })).toBeVisible()
    expect(within(row).getByRole('button', { name: `Delete ${EVENT.name}` })).toBeVisible()
    expect(vi.mocked(fetch).mock.calls.some(([path]) => path === '/api/events?scope=all')).toBe(true)
  })

  it('creates a zero-capacity event with exact price and an explicitly converted IST timestamp', async () => {
    vi.stubGlobal('fetch', adminApi((path, init) => path === '/api/events' && init.method === 'POST' ? json({ ...EVENT, event_code: 'NEW-DEMO' }, 201) : undefined))
    const user = await open('/admin/new')
    await screen.findByRole('heading', { name: 'Put something good on the calendar.' })
    await createFields(user)
    await user.click(screen.getByRole('button', { name: 'Create event' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Event created.')
    const call = vi.mocked(fetch).mock.calls.find(([path, init]) => path === '/api/events' && init?.method === 'POST')!
    expect(JSON.parse(String(call[1]?.body))).toEqual({ event_code: 'NEW-DEMO', name: 'An original new evening', venue: 'Paper Hall', category: 'Music', description: null, event_datetime: '2035-01-03T12:30:00.000Z', ticket_price: '25.50', available_seats: 0 })
  })

  it('keeps all form input on a duplicate event code conflict', async () => {
    vi.stubGlobal('fetch', adminApi((path, init) => path === '/api/events' && init.method === 'POST' ? failure('EVENT_CODE_EXISTS') : undefined))
    const user = await open('/admin/new')
    await screen.findByRole('heading', { name: 'Put something good on the calendar.' })
    await createFields(user); await user.click(screen.getByRole('button', { name: 'Create event' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('code already exists')
    expect(screen.getByLabelText('Event name')).toHaveValue('An original new evening')
    expect(screen.getByLabelText('Ticket price (INR)')).toHaveValue('25.50')
  })

  it('edits only changed metadata and never exposes direct inventory inputs', async () => {
    vi.stubGlobal('fetch', adminApi((path, init) => path === `/api/events/${EVENT.id}` && init.method === 'PUT' ? json({ ...EVENT, name: 'A revised evening' }) : undefined))
    const user = await open(`/admin/${EVENT.id}/edit`)
    const name = await screen.findByLabelText('Event name')
    expect(screen.queryByLabelText('Initial capacity')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Available seats')).not.toBeInTheDocument()
    await user.clear(name); await user.type(name, 'A revised evening')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Event updated.')
    const call = vi.mocked(fetch).mock.calls.find(([, init]) => init?.method === 'PUT')!
    expect(JSON.parse(String(call[1]?.body))).toEqual({ name: 'A revised evening' })
  })

  it('disables rescheduling when confirmed tickets exist and explains immutable booking prices', async () => {
    vi.stubGlobal('fetch', adminApi(path => path === `/api/events/${EVENT.id}` ? json({ ...EVENT, available_seats: 8 }) : undefined))
    await open(`/admin/${EVENT.id}/edit`)
    expect(await screen.findByLabelText('Event date & time (IST)')).toBeDisabled()
    expect(screen.getByText(/Confirmed bookings lock the schedule/)).toBeVisible()
    expect(screen.getByText(/Existing bookings keep their original prices/)).toBeVisible()
  })

  it('adds only positive integer seats and waits for server confirmation before refreshing', async () => {
    let added = false
    vi.stubGlobal('fetch', adminApi(path => {
      if (path.endsWith('/add-seats')) { added = true; return json({ ...EVENT, total_capacity: 13, available_seats: 13 }) }
      if (path === '/api/events?scope=all') return json([{ ...EVENT, total_capacity: added ? 13 : 10, available_seats: added ? 13 : 10 }])
    }))
    const user = await open()
    await user.click(await screen.findByRole('button', { name: `Add seats to ${EVENT.name}` }))
    const input = screen.getByLabelText('Seats to add')
    await user.type(input, '1.5'); await user.click(screen.getByRole('button', { name: 'Add seats' }))
    expect(await screen.findByText('Enter a positive whole number, up to 2,147,483,647.')).toBeVisible()
    expect(vi.mocked(fetch).mock.calls.some(([path]) => String(path).endsWith('/add-seats'))).toBe(false)
    await user.clear(input); await user.type(input, '3'); await user.click(screen.getByRole('button', { name: 'Add seats' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Seats added.')
    const call = vi.mocked(fetch).mock.calls.find(([path]) => String(path).endsWith('/add-seats'))!
    expect(JSON.parse(String(call[1]?.body))).toEqual({ seats: 3 })
    await waitFor(() => expect(screen.getByText('13 available / 13 total')).toBeVisible())
  })

  it('retains an event when deletion is refused because booking history exists', async () => {
    vi.stubGlobal('fetch', adminApi((path, init) => path === `/api/events/${EVENT.id}` && init.method === 'DELETE' ? failure('EVENT_HAS_BOOKINGS') : undefined))
    const user = await open()
    await user.click(await screen.findByRole('button', { name: `Delete ${EVENT.name}` }))
    expect(screen.getByRole('button', { name: 'Keep event' })).toHaveFocus()
    await user.click(screen.getByRole('button', { name: 'Delete event' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('booking history')
    expect(screen.getByRole('dialog')).toBeVisible()
    expect(screen.getByRole('row', { name: new RegExp(EVENT.name) })).toBeInTheDocument()
  })

  it('deletes only after confirmation and accepts the documented empty 204 response', async () => {
    let deleted = false
    vi.stubGlobal('fetch', adminApi((path, init) => {
      if (path === `/api/events/${EVENT.id}` && init.method === 'DELETE') { deleted = true; return new Response(null, { status: 204 }) }
      if (path === '/api/events?scope=all') return json(deleted ? [] : [EVENT])
    }))
    const user = await open()
    await user.click(await screen.findByRole('button', { name: `Delete ${EVENT.name}` }))
    await user.click(screen.getByRole('button', { name: 'Delete event' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Event deleted.')
    await waitFor(() => expect(screen.queryByRole('row', { name: new RegExp(EVENT.name) })).not.toBeInTheDocument())
  })
})
