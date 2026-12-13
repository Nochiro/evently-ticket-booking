// H03/R02/R09 T95: startup is read-only, gates routing and never replays a booking.
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import App from './App'
import { failure, json, mockApi, route, USER } from './test-fixtures'

const restored = () => ({ user: USER, csrf_token: 'session-bound-csrf', expires_at: new Date(Date.now() + 120000).toISOString() })

it('restores a protected bookmark on startup without submitting a mutation', async () => {
  route('/bookings')
  const storage = vi.spyOn(Storage.prototype, 'setItem')
  vi.stubGlobal('fetch', mockApi((path, init) => path === '/api/auth/session' && (!init.method || init.method === 'GET') ? json(restored()) : undefined))
  render(<App />)
  expect(await screen.findByRole('heading', { name: 'My Bookings' })).toBeVisible()
  expect(window.location.pathname).toBe('/bookings')
  expect(vi.mocked(fetch).mock.calls.every(([, init]) => !init?.method || init.method === 'GET')).toBe(true)
  expect(storage).not.toHaveBeenCalled()
})

it('waits for restoration and ignores its result after unmount', async () => {
  route('/bookings')
  let resolve!: (response: Response) => void
  const pending = new Promise<Response>(done => { resolve = done })
  vi.stubGlobal('fetch', mockApi(path => path === '/api/auth/session' ? pending : undefined))
  const view = render(<App />)
  expect(screen.getByRole('status')).toHaveTextContent('Restoring your session')
  expect(window.location.pathname).toBe('/bookings')
  expect(screen.queryByLabelText('Email address')).not.toBeInTheDocument()
  view.unmount()
  await act(async () => resolve(json(restored())))
  expect(fetch).toHaveBeenCalledTimes(1)
})

it('requires reauthentication after an expired cookie without attempting a booking', async () => {
  route('/events/private-bookmark')
  vi.stubGlobal('fetch', mockApi(path => path === '/api/auth/session' ? failure('UNAUTHENTICATED', 401) : undefined))
  render(<App />)
  expect(await screen.findByLabelText('Email address')).toBeVisible()
  await waitFor(() => expect(window.location.pathname).toBe('/login'))
  expect(fetch).toHaveBeenCalledTimes(1)
})

it('offers an explicit read-only retry after startup network failure', async () => {
  let offline = true
  vi.stubGlobal('fetch', mockApi(path => {
    if (path === '/api/auth/session') return offline ? Promise.reject(new TypeError('offline')) : json(restored())
  }))
  route('/bookings'); render(<App />)
  expect(await screen.findByRole('alert')).toHaveTextContent('could not restore')
  expect(window.location.pathname).toBe('/bookings')
  offline = false
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByRole('heading', { name: 'My Bookings' })).toBeVisible()
  expect(vi.mocked(fetch).mock.calls.every(([, init]) => init?.method === 'GET')).toBe(true)
})

it('keeps failed logout visible, retries with CSRF, and ignores an older focus read', async () => {
  let focusRead = false, failLogout = true, deleted = false
  let resolve!: (response: Response) => void
  const pending = new Promise<Response>(done => { resolve = done })
  vi.stubGlobal('fetch', mockApi((path, init) => {
    if (path !== '/api/auth/session') return
    if (init.method === 'DELETE') {
      expect(new Headers(init.headers).get('X-CSRF-Token')).toBe('session-bound-csrf')
      expect(init.credentials).toBe('include')
      if (failLogout) return Promise.reject(new TypeError('offline'))
      deleted = true; return new Response(null, { status: 204 })
    }
    if (deleted) return failure('UNAUTHENTICATED', 401)
    return focusRead ? pending : json(restored())
  }))
  render(<App />)
  await screen.findByRole('button', { name: 'Sign out' })
  focusRead = true
  act(() => window.dispatchEvent(new Event('focus')))
  await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Sign out could not be confirmed')
  expect(screen.getByRole('button', { name: 'Sign out' })).toBeEnabled()
  failLogout = false
  await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  expect(await screen.findByLabelText('Email address')).toBeVisible()
  await act(async () => resolve(json(restored())))
  expect(screen.queryByRole('button', { name: 'Sign out' })).not.toBeInTheDocument()
  expect(vi.mocked(fetch).mock.calls.filter(([, init]) => init?.method === 'DELETE')).toHaveLength(2)
  expect(vi.mocked(fetch).mock.calls.some(([, init]) => init?.method === 'POST')).toBe(false)
})
