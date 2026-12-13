import { vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

export const USER = { id: '00000000-0000-0000-0000-000000000002', name: 'Asha', email: 'asha@example.com', role: 'customer', created_at: '2026-01-01T00:00:00Z' }
export const SESSION = { user: USER, csrf_token: 'test-only-csrf', expires_at: new Date(Date.now() + 1800000).toISOString() }
export const EVENT = { id: '00000000-0000-0000-0000-000000000101', event_code: 'EVENING-1', name: 'An evening in orbit', venue: 'Paper Hall, Bengaluru', category: 'Music', description: 'A small room, a new sound. An original fictional event.', event_datetime: '2035-01-02T13:00:00Z', ticket_price: '125.50', currency: 'INR', total_capacity: 10, available_seats: 10, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z' }
export const BOOKING = { id: '00000000-0000-0000-0000-000000000201', user_id: USER.id, event_id: EVENT.id, event: { id: EVENT.id, event_code: EVENT.event_code, name: EVENT.name, venue: EVENT.venue, category: EVENT.category, event_datetime: EVENT.event_datetime }, tickets: 2, unit_price_snapshot: '125.50', total_price: '251.00', currency: 'INR', booked_at: '2026-12-12T00:00:00Z', status: 'confirmed', cancelled_at: null }

export function json(value: unknown, status = 200) { return new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } }) }
export function failure(code: string, status = 409, fields: { field: string; code: string; message: string }[] = []) { return json({ error: { code, message: 'A safe server message.', fields } }, status) }
export function mockApi(override?: (path: string, init: RequestInit) => Response | Promise<Response> | undefined) {
  let authenticated = false
  return vi.fn(async (input: string | URL | Request, init: RequestInit = {}) => {
    const path = String(input)
    const custom = override?.(path, init)
    if (custom) {
      const response = await custom
      if (path === '/api/auth/session' && init.method === 'POST' && response.ok) authenticated = true
      return response
    }
    if (path === '/api/auth/session') {
      if (init.method === 'POST') { authenticated = true; return json(SESSION) }
      if (init.method === 'DELETE') { authenticated = false; return new Response(null, { status: 204 }) }
      return authenticated ? json(SESSION) : failure('UNAUTHENTICATED', 401)
    }
    if (path === '/api/auth/register') return json(USER, 201)
    if (path === '/api/auth/me') return json(USER)
    if (path === '/api/bookings/me') return json([])
    if (path === '/api/events' || path.startsWith('/api/events/search')) return json([EVENT])
    if (path === `/api/events/${EVENT.id}`) return json(EVENT)
    return failure('NOT_FOUND', 404)
  })
}

export function route(path: string) { window.history.replaceState({}, '', path); window.dispatchEvent(new PopStateEvent('popstate')) }

export async function login() {
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Email address'), USER.email)
  await user.type(screen.getByLabelText('Password', { exact: true }), 'test-only-passphrase')
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Sign out' })
  return user
}
