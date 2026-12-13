// H02 T89: counts come from API inventory; layouts and last-seat states remain truthful.
import { act, render, screen, within } from '@testing-library/react'
import { beforeEach, expect, it, vi } from 'vitest'
import App from './App'
import { EVENT, failure, json, login, mockApi, route } from './test-fixtures'

const FLAGSHIP = { ...EVENT, seating_mode: 'reserved', seat_columns: 8, total_capacity: 40, available_seats: 1 }
const layout = (columns: number, rows: number, available = 1) => Array.from({ length: columns * rows }, (_, index) => ({
  id: `00000000-0000-0000-0000-${String(index + 1).padStart(12, '0')}`,
  label: `${String.fromCharCode(65 + Math.floor(index / columns))}${index % columns + 1}`,
  row_number: Math.floor(index / columns) + 1, seat_number: index % columns + 1, available: index < available,
}))
beforeEach(() => route('/login'))

it('distinguishes seating modes and exposes real last-seat capacity in the catalogue', async () => {
  const general = { ...EVENT, id: '00000000-0000-0000-0000-000000000102', name: 'Creative workshop', total_capacity: 30, available_seats: 1 }
  vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? json([FLAGSHIP, general]) : undefined))
  render(<App />); await login()
  const reserved = within(await screen.findByRole('article', { name: EVENT.name }))
  expect(reserved.getByText('Reserved seating')).toBeVisible()
  expect(reserved.getByText('Choose seats')).toBeVisible()
  expect(reserved.getByText('Last seat')).toBeVisible()
  expect(reserved.getByText('1 seat available', { exact: false })).toBeVisible()
  expect(reserved.getByText('39 booked / 40 capacity')).toBeVisible()
  expect(reserved.getByRole('meter')).toHaveAttribute('value', '39')
  const ga = within(screen.getByRole('article', { name: general.name }))
  expect(ga.getByText('General admission')).toBeVisible()
  expect(ga.getByText('Book tickets')).toBeVisible()
  expect(ga.getByText('Last ticket')).toBeVisible()
  expect(ga.getByText('1 ticket available', { exact: false })).toBeVisible()
})

it('renders exactly 39 unavailable seats, one selectable seat and capacity totals', async () => {
  vi.stubGlobal('fetch', mockApi(path => path.endsWith('/seats') ? json(layout(8, 5)) : path === `/api/events/${EVENT.id}` ? json(FLAGSHIP) : undefined))
  render(<App />); const user = await login(); act(() => route(`/events/${EVENT.id}`))
  await screen.findByRole('button', { name: 'Seat A1, available' })
  expect(screen.getAllByRole('button', { name: /^Seat .*booked$/ })).toHaveLength(39)
  expect(screen.getAllByRole('button', { name: /^Seat .*available$/ })).toHaveLength(1)
  expect(screen.getByText('Total capacity').nextElementSibling).toHaveTextContent('40')
  expect(screen.getByText('Booked seats').nextElementSibling).toHaveTextContent('39')
  expect(screen.getByText('Available seats').nextElementSibling).toHaveTextContent('1')
  expect(screen.getByText('Last seat')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Seat A1, available' }))
  expect(screen.getByText('₹125.50', { selector: 'output' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Book 1 ticket' })).toBeEnabled()
})

it('shows sold out after a stale final-seat conflict and recovers on authoritative focus refresh', async () => {
  let available = 1
  vi.stubGlobal('fetch', mockApi(path => {
    if (path.endsWith('/book')) { available = 0; return failure('SEATS_UNAVAILABLE') }
    if (path.endsWith('/seats')) return json(layout(8, 5, available))
    if (path === `/api/events/${EVENT.id}`) return json({ ...FLAGSHIP, available_seats: available })
  }))
  render(<App />); const user = await login(); act(() => route(`/events/${EVENT.id}`))
  await user.click(await screen.findByRole('button', { name: 'Seat A1, available' }))
  await user.click(screen.getByRole('button', { name: 'Book 1 ticket' }))
  expect(await screen.findByText('Sold out', { exact: true })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Booking unavailable' })).toBeDisabled()
  expect(screen.getByText('Booked seats').nextElementSibling).toHaveTextContent('40')
  available = 1; act(() => window.dispatchEvent(new Event('focus')))
  expect(await screen.findByRole('button', { name: 'Seat A1, selected' })).toBeEnabled()
  expect(screen.getByText('Last seat')).toBeVisible()
  expect(screen.getByText('Available seats').nextElementSibling).toHaveTextContent('1')
})

it('uses the cinema event dimensions and screen orientation without fixed map rows', async () => {
  vi.stubGlobal('fetch', mockApi(path => path.endsWith('/seats') ? json(layout(12, 8, 36)) : path === `/api/events/${EVENT.id}` ? json({ ...FLAGSHIP, category: 'Film', seat_columns: 12, total_capacity: 96, available_seats: 36 }) : undefined))
  render(<App />); await login(); act(() => route(`/events/${EVENT.id}`))
  await screen.findByRole('button', { name: 'Seat H12, booked' })
  expect(screen.getByText('Screen / front')).toBeVisible()
  expect(screen.getAllByRole('group', { name: /^Row / })).toHaveLength(8)
  expect(screen.getAllByRole('button', { name: /^Seat / })).toHaveLength(96)
  expect(screen.getByText('8 rows · up to 12 seats per row')).toBeVisible()
})
