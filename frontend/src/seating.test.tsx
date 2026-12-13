// Owner H01 T86: observable selection, authoritative refresh and retained ticket identity.
import { act, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, it, vi } from 'vitest'
import App from './App'
import { BOOKING, EVENT, failure, json, login, mockApi, route } from './test-fixtures'

const SEATS = ['A1', 'A2', 'B1', 'B2'].map((label, index) => ({ id: `00000000-0000-0000-0000-00000000030${index}`, label, row_number: index < 2 ? 1 : 2, seat_number: index % 2 + 1, available: true }))
const RESERVED = { ...EVENT, seating_mode: 'reserved', seat_columns: 2, available_seats: 4, total_capacity: 4 }
const references = (indexes: number[]) => indexes.map(index => ({ id: SEATS[index]!.id, label: SEATS[index]!.label }))
beforeEach(() => { route('/login') })
function network(extra?: (path: string, init: RequestInit) => Response | Promise<Response> | undefined) {
  vi.stubGlobal('fetch', mockApi((path, init) => extra?.(path, init) ?? (path === `/api/events/${EVENT.id}` ? json(RESERVED) : path.endsWith('/seats') ? json(SEATS) : undefined)))
}
async function open() { render(<App />); const user = await login(); act(() => route(`/events/${EVENT.id}`)); return user }
const seat = (label: string) => screen.getByRole('button', { name: new RegExp(`^Seat ${label},`) })
const posts = () => vi.mocked(fetch).mock.calls.filter(([path]) => String(path).endsWith('/book'))

it('selects numbered seats and confirms only server-returned seat identities', async () => {
  network(path => path.endsWith('/book') ? json({ ...BOOKING, seats: references([0, 3]) }, 201) : undefined)
  const user = await open()
  await screen.findByRole('button', { name: 'Seat A1, available' })
  expect(screen.getByText('Stage / front')).toBeVisible()
  expect(screen.queryByRole('textbox', { name: 'Tickets' })).not.toBeInTheDocument()
  await user.click(seat('A1')); await user.click(seat('B2'))
  expect(seat('A1')).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getByText('₹251.00')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Book 2 tickets' }))
  expect(await screen.findByRole('heading', { name: "You're going." })).toBeVisible()
  expect(screen.getByText('A1, B2', { exact: true })).toBeVisible()
  expect(JSON.parse(String(posts()[0]![1]?.body))).toEqual({ tickets: 2, seat_ids: [SEATS[0]!.id, SEATS[3]!.id] })
})

it('refreshes conflicts, identifies the lost selection and permits a deliberate alternative', async () => {
  let changed = false
  network(path => {
    if (path.endsWith('/book')) { changed = true; return failure('SEATS_UNAVAILABLE') }
    if (path.endsWith('/seats')) return json(SEATS.map((item, index) => ({ ...item, available: !(changed && index === 0) })))
  })
  const user = await open(); await screen.findByRole('button', { name: 'Seat A1, available' })
  await user.click(seat('A1')); await user.click(seat('A2'))
  await user.click(screen.getByRole('button', { name: 'Book 2 tickets' }))
  expect(await screen.findByText('No longer available: A1. Choose alternatives.')).toBeVisible()
  expect(seat('A1')).toBeDisabled()
  expect(seat('A2')).toHaveAttribute('aria-pressed', 'true')
  await user.click(seat('B1'))
  expect(screen.getByRole('button', { name: 'Book 2 tickets' })).toBeEnabled()
  expect(posts()).toHaveLength(1)
})

it('refreshes on window focus and supports native keyboard seat selection', async () => {
  let changed = false
  network(path => path.endsWith('/seats') ? json(SEATS.map((item, index) => ({ ...item, available: !(changed && index === 0) }))) : undefined)
  const user = await open(); await screen.findByRole('button', { name: 'Seat A1, available' })
  seat('A1').focus(); await user.keyboard(' ')
  expect(seat('A1')).toHaveAttribute('aria-pressed', 'true')
  changed = true; act(() => window.dispatchEvent(new Event('focus')))
  await waitFor(() => expect(seat('A1')).toBeDisabled())
  expect(screen.getByText('No longer available: A1. Choose alternatives.')).toBeVisible()
  expect(posts()).toHaveLength(0)
})

it('blocks duplicate submission and never replays an uncertain selected-seat booking', async () => {
  let resolve!: (response: Response) => void
  const pending = new Promise<Response>(done => { resolve = done })
  network(path => path.endsWith('/book') ? pending : undefined)
  const user = await open(); await screen.findByRole('button', { name: 'Seat A1, available' })
  await user.click(seat('A1')); await user.click(screen.getByRole('button', { name: 'Book 1 ticket' }))
  expect(seat('A2')).toBeDisabled()
  expect(posts()).toHaveLength(1)
  await act(async () => { resolve(failure('INTERNAL_ERROR', 500)) })
  expect(await screen.findByText('Your booking outcome is uncertain. Check My Bookings before trying again.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Book 1 ticket' })).toBeDisabled()
  expect(posts()).toHaveLength(1)
})

it('shows stored seat labels in private booking history', async () => {
  network(path => path === '/api/bookings/me' ? json([{ ...BOOKING, seats: references([0, 1]) }]) : undefined)
  render(<App />); await login(); act(() => route('/bookings'))
  expect(await screen.findByText('Seats A1, A2')).toBeVisible()
})

it('moves the mobile booking shortcut to the available seat map', async () => {
  network()
  const user = await open(); await screen.findByRole('button', { name: 'Seat A1, available' })
  await user.click(screen.getByRole('button', { name: 'Choose tickets' }))
  expect(seat('A1')).toHaveFocus()
})

it('refreshes the event counter with the map when focus returns to a sold-out event', async () => {
  let changed = false
  network(path => path.endsWith('/seats') ? json(SEATS.map(seat => ({ ...seat, available: !changed }))) : path === `/api/events/${EVENT.id}` ? json({ ...RESERVED, available_seats: changed ? 0 : 4 }) : undefined)
  const user = await open(); await screen.findByRole('button', { name: 'Seat A1, available' })
  await user.click(seat('A1')); changed = true
  act(() => window.dispatchEvent(new Event('focus')))
  expect(await screen.findByText('Sold out', { exact: true })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Booking unavailable' })).toBeDisabled()
})
