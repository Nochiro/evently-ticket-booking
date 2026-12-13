// R02/R09 T50/T07: observable auth, trusted principal, cookie session and recovery.
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { failure, json, SESSION, mockApi, route, USER } from './test-fixtures'

beforeEach(() => { route('/login'); vi.stubGlobal('fetch', mockApi()) })

async function signIn() {
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Email address'), USER.email)
  await user.type(screen.getByLabelText('Password', { exact: true }), 'test-only-passphrase')
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  return user
}

describe('authentication', () => {
  it('protects a bookmarked event and shows a real sign-in form without fetching protected data', async () => {
    route('/events/private-bookmark')
    render(<App />)
    expect(await screen.findByLabelText('Email address')).toBeVisible()
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeVisible()
    expect(vi.mocked(fetch).mock.calls.map(([path]) => path)).toEqual(['/api/auth/session'])
    await waitFor(() => {
      expect(window.location.search).toContain('next=')
      expect(new URLSearchParams(window.location.search).get('next')).toBe('/events/private-bookmark')
    })
  })

  it('registers only the documented fields and offers sign in rather than claiming a session', async () => {
    route('/register')
    render(<App />)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Your name'), 'Asha')
    await user.type(await screen.findByLabelText('Email address'), USER.email)
    await user.type(screen.getByLabelText('Password', { exact: true }), 'a long passphrase')
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByRole('heading', { name: "You're on the list." })).toBeVisible()
    const call = vi.mocked(fetch).mock.calls.find(([path]) => path === '/api/auth/register')!
    expect(JSON.parse(String(call[1]?.body))).toEqual({ name: 'Asha', email: USER.email, password: 'a long passphrase' })
    expect(screen.getByRole('link', { name: 'Continue to sign in' })).toHaveAttribute('href', '/login')
    expect(screen.queryByRole('button', { name: 'Sign out' })).not.toBeInTheDocument()
  })

  it('validates the approved password boundary, focuses the field and preserves name/email', async () => {
    route('/register')
    render(<App />)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Your name'), 'Asha')
    await user.type(await screen.findByLabelText('Email address'), USER.email)
    await user.type(screen.getByLabelText('Password', { exact: true }), 'short')
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Use 8–128 characters.')).toBeVisible()
    expect(screen.getByLabelText('Password', { exact: true })).toHaveFocus()
    expect(screen.getByLabelText('Email address')).toHaveValue(USER.email)
    expect(vi.mocked(fetch).mock.calls.map(([path]) => path)).toEqual(['/api/auth/session'])
  })

  it('shows generic invalid credentials, retains email and can reveal/hide the password', async () => {
    vi.stubGlobal('fetch', mockApi((path, init) => path === '/api/auth/session' && init.method === 'POST' ? failure('INVALID_CREDENTIALS', 401) : undefined))
    render(<App />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Show password' }))
    expect(screen.getByLabelText('Password', { exact: true })).toHaveAttribute('type', 'text')
    await user.click(screen.getByRole('button', { name: 'Hide password' }))
    await signIn()
    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is incorrect.')
    expect(screen.getByLabelText('Email address')).toHaveValue(USER.email)
    expect(screen.getByLabelText('Password', { exact: true })).toHaveAttribute('type', 'password')
  })

  it('uses the current-user endpoint, navigates safely and never persists the bearer token', async () => {
    route('/login?next=//untrusted.example')
    const persist = vi.spyOn(Storage.prototype, 'setItem')
    render(<App />)
    await signIn()
    expect(await screen.findByRole('button', { name: 'Sign out' })).toBeVisible()
    expect(window.location.pathname).toBe('/events')
    const call = vi.mocked(fetch).mock.calls.find(([path, init]) => path === '/api/auth/session' && init?.method === 'POST')!
    expect(new Headers(call[1]?.headers).get('Authorization')).toBeNull()
    expect(call[1]?.credentials).toBe('include')
    expect(persist).not.toHaveBeenCalled()
    expect(screen.queryByRole('link', { name: 'Admin' })).not.toBeInTheDocument()
  })

  it('disables a pending login and sends exactly one request on repeated submit', async () => {
    let resolve!: (value: Response) => void
    const pending = new Promise<Response>(done => { resolve = done })
    vi.stubGlobal('fetch', mockApi((path, init) => path === '/api/auth/session' && init.method === 'POST' ? pending : undefined))
    render(<App />)
    await signIn()
    const button = screen.getByRole('button', { name: 'Signing in…' })
    expect(button).toBeDisabled()
    fireEvent.submit(button.closest('form')!)
    expect(vi.mocked(fetch).mock.calls.filter(([path, init]) => path === '/api/auth/session' && init?.method === 'POST')).toHaveLength(1)
    await act(async () => { resolve(json(SESSION)) })
    expect(await screen.findByRole('button', { name: 'Sign out' })).toBeVisible()
  })

  it('clears an expired session on a protected 401 and explains reauthentication', async () => {
    let expired = false
    vi.stubGlobal('fetch', mockApi(path => path === '/api/auth/session' && expired ? failure('UNAUTHENTICATED', 401) : undefined))
    render(<App />)
    await signIn()
    await screen.findByRole('button', { name: 'Sign out' })
    expired = true
    act(() => window.dispatchEvent(new Event('focus')))
    expect(await screen.findByRole('alert')).toHaveTextContent('Your session expired. Sign in again to continue.')
    expect(screen.queryByRole('button', { name: 'Sign out' })).not.toBeInTheDocument()
    expect(screen.getByLabelText('Email address')).toBeVisible()
  })

  it('uses trusted current role for administrator navigation and refuses a customer admin route', async () => {
    vi.stubGlobal('fetch', mockApi((path, init) => path === '/api/auth/session' && init.method === 'POST' ? json({ ...SESSION, user: { ...USER, role: 'admin' } }) : undefined))
    render(<App />)
    await signIn()
    await screen.findByRole('button', { name: 'Sign out' })
    act(() => route('/admin'))
    expect(await screen.findByRole('heading', { name: 'This area is for administrators.' })).toBeVisible()
    expect(screen.queryByRole('link', { name: 'Admin' })).not.toBeInTheDocument()
  })

  it('signs out, clears protected navigation and does not retain a session after a fresh mount', async () => {
    const view = render(<App />)
    const user = await signIn()
    await screen.findByRole('button', { name: 'Sign out' })
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    expect(await screen.findByLabelText('Email address')).toBeVisible()
    view.unmount()
    route('/bookings')
    render(<App />)
    await waitFor(() => expect(within(screen.getByRole('main')).getByLabelText('Email address')).toBeVisible())
  })
})
