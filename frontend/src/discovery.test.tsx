// R03/R09/R10 T51/T56/T57: real catalogue contracts, URL filters, race and boundary UX.
import { act, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { EVENT, failure, json, login, mockApi, route } from './test-fixtures'

beforeEach(() => { route('/login'); vi.stubGlobal('fetch', mockApi()) })

describe('event discovery', () => {
  it('renders actual events with explicit Book controls, exact prices, timezones and sold-out detail links', async () => {
    const sold = { ...EVENT, id: '00000000-0000-0000-0000-000000000102', name: 'The listening room', available_seats: 0 }
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? json([EVENT, sold]) : undefined))
    render(<App />)
    await login()
    const lead = await screen.findByRole('article', { name: EVENT.name })
    expect(within(lead).getByRole('button', { name: `Book ${EVENT.name}` })).toBeEnabled()
    expect(within(lead).getByText('₹125.50')).toBeVisible()
    expect(within(lead).getByText(/IST/)).toBeVisible()
    const soldOut = screen.getByRole('article', { name: sold.name })
    expect(within(soldOut).getByRole('button', { name: `Book ${sold.name}` })).toBeDisabled()
    expect(within(soldOut).getByText('Sold out')).toBeVisible()
    expect(within(soldOut).getByRole('link', { name: `Details for ${sold.name}` })).toHaveAttribute('href', `/events/${sold.id}`)
    expect(screen.getByText('2 upcoming events')).toBeVisible()
  })

  it('opens actual event details and the ticket section from its Book control', async () => {
    render(<App />)
    const user = await login()
    await user.click(await screen.findByRole('button', { name: `Book ${EVENT.name}` }))
    expect(await screen.findByRole('heading', { level: 1, name: EVENT.name })).toBeVisible()
    expect(screen.getByText(EVENT.description)).toBeVisible()
    expect(window.location.pathname + window.location.hash).toBe(`/events/${EVENT.id}#tickets`)
  })

  it('combines all seven filters, preserves URL state and supports removing a filter', async () => {
    render(<App />)
    const user = await login()
    await screen.findByRole('article', { name: EVENT.name })
    await user.click(screen.getByRole('button', { name: 'All filters' }))
    const dialog = screen.getByRole('dialog', { name: 'Find your kind of evening' })
    const fields = within(dialog)
    await user.type(fields.getByLabelText('Event name'), 'orbit%_')
    await user.type(fields.getByLabelText('Venue'), 'Paper Hall')
    await user.type(fields.getByLabelText('Category'), 'Music')
    await user.type(fields.getByLabelText('From date'), '2035-01-01')
    await user.type(fields.getByLabelText('To date'), '2035-01-03')
    await user.type(fields.getByLabelText('Minimum price (INR)'), '0.00')
    await user.type(fields.getByLabelText('Maximum price (INR)'), '150.50')
    await user.click(fields.getByRole('button', { name: 'Apply filters' }))
    await waitFor(() => expect(vi.mocked(fetch).mock.calls.some(([path]) => String(path).startsWith('/api/events/search?'))).toBe(true))
    const params = new URLSearchParams(window.location.search)
    expect(Object.fromEntries(params)).toEqual({ name: 'orbit%_', venue: 'Paper Hall', category: 'Music', date_from: '2035-01-01', date_to: '2035-01-03', price_min: '0.00', price_max: '150.50' })
    await user.click(await screen.findByRole('button', { name: 'Remove Event name: orbit%_' }))
    expect(new URLSearchParams(window.location.search).has('name')).toBe(false)
    expect(new URLSearchParams(window.location.search).get('venue')).toBe('Paper Hall')
  })

  it('rejects reversed ranges locally and keeps the filter dialog open with focus on the field', async () => {
    render(<App />)
    const user = await login()
    await screen.findByRole('article', { name: EVENT.name })
    await user.click(screen.getByRole('button', { name: 'All filters' }))
    await user.type(screen.getByLabelText('Minimum price (INR)'), '20')
    await user.type(screen.getByLabelText('Maximum price (INR)'), '10')
    await user.click(screen.getByRole('button', { name: 'Apply filters' }))
    expect(await screen.findByText('Maximum price must be at least the minimum.')).toBeVisible()
    expect(screen.getByLabelText('Maximum price (INR)')).toHaveFocus()
    expect(vi.mocked(fetch).mock.calls.filter(([path]) => String(path).includes('/search'))).toHaveLength(0)
  })

  it('returns focus after dismissing filters with Escape', async () => {
    render(<App />)
    const user = await login()
    await screen.findByRole('article', { name: EVENT.name })
    const trigger = screen.getByRole('button', { name: 'All filters' })
    await user.click(trigger)
    expect(screen.getByLabelText('Event name')).toHaveFocus()
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(trigger).toHaveFocus()
  })

  it('distinguishes an empty catalogue from an empty filtered result and can clear filters', async () => {
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' || path.startsWith('/api/events/search') ? json([]) : undefined))
    render(<App />)
    const user = await login()
    expect(await screen.findByRole('heading', { name: 'A little quiet, for now.' })).toBeVisible()
    act(() => route('/events?name=NoMatch'))
    expect(await screen.findByRole('heading', { name: 'No evenings match just yet.' })).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Clear filters' }))
    expect(window.location.pathname + window.location.search).toBe('/events')
  })

  it('shows honest loading and a read failure with an explicit safe retry', async () => {
    let resolve!: (response: Response) => void
    let failed = true
    const pending = new Promise<Response>(done => { resolve = done })
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? (failed ? pending : json([EVENT])) : undefined))
    render(<App />)
    const user = await login()
    expect(screen.getByRole('status')).toHaveTextContent('Loading the programme…')
    await act(async () => { resolve(failure('TEMPORARILY_UNAVAILABLE', 503)) })
    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable')
    failed = false
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('article', { name: EVENT.name })).toBeVisible()
  })

  it('ignores a stale search response even when its transport ignores abort', async () => {
    let resolveOld!: (response: Response) => void
    const old = new Promise<Response>(done => { resolveOld = done })
    vi.stubGlobal('fetch', mockApi(path => path.includes('name=old') ? old : path.includes('name=new') ? json([{ ...EVENT, name: 'New result' }]) : undefined))
    render(<App />)
    await login()
    await screen.findByRole('article', { name: EVENT.name })
    act(() => route('/events?name=old'))
    await waitFor(() => expect(vi.mocked(fetch).mock.calls.some(([path]) => String(path).includes('name=old'))).toBe(true))
    act(() => route('/events?name=new'))
    expect(await screen.findByRole('article', { name: 'New result' })).toBeVisible()
    await act(async () => { resolveOld(json([{ ...EVENT, name: 'Old result' }])) })
    expect(screen.queryByRole('article', { name: 'Old result' })).not.toBeInTheDocument()
    expect(screen.getByRole('article', { name: 'New result' })).toBeVisible()
  })

  it('disables Book when an event starts while the catalogue remains open', async () => {
    vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
    const now = Date.now()
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? json([{ ...EVENT, event_datetime: new Date(now + 1500).toISOString() }]) : undefined))
    render(<App />)
    await login()
    const button = await screen.findByRole('button', { name: `Book ${EVENT.name}` })
    expect(button).toBeEnabled()
    act(() => vi.advanceTimersByTime(2000))
    expect(button).toBeDisabled()
    expect(screen.getByText('Started')).toBeVisible()
  })

  it('handles malformed successful event data without exposing or crashing on its contents', async () => {
    vi.stubGlobal('fetch', mockApi(path => path === '/api/events' ? json([{ ...EVENT, ticket_price: 'private-invalid' }]) : undefined))
    render(<App />)
    await login()
    expect(await screen.findByRole('alert')).toHaveTextContent('unreadable response')
    expect(screen.queryByText('private-invalid')).not.toBeInTheDocument()
  })
})
