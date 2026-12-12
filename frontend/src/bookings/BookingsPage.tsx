import { useRef, useState } from 'react'
import { ApiError } from '../api'
import { useAuth } from '../auth/context'
import { Dialog } from '../components/Dialog'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import { useNow } from '../hooks/useNow'
import { useResource } from '../hooks/useResource'
import { BookingRow } from './BookingRow'
import { decodeBooking, decodeBookings } from './types'
import type { Booking } from './types'

export function BookingsPage() {
  const { api } = useAuth()
  const resource = useResource('/api/bookings/me', decodeBookings)
  const now = useNow()
  const [selected, setSelected] = useState<Booking | null>(null)
  const [pending, setPending] = useState(false)
  const [message, setMessage] = useState('')
  const [issue, setIssue] = useState<ApiError | null>(null)
  const [uncertain, setUncertain] = useState(false)
  const locked = useRef(false)
  const upcoming = (resource.data ?? []).filter(item => item.status === 'confirmed' && Date.parse(item.event.event_datetime) > now)
  const history = (resource.data ?? []).filter(item => !upcoming.includes(item))
  const eligible = selected && selected.status === 'confirmed' && Date.parse(selected.event.event_datetime) > now
  async function cancel() {
    if (!selected || !eligible || locked.current || uncertain) return
    locked.current = true; setPending(true); setIssue(null); setMessage('')
    try {
      await api(`/api/bookings/${selected.id}/cancel`, decodeBooking, { method: 'POST' })
      setSelected(null); setMessage('Booking cancelled. Your seats have been returned.'); resource.reload()
    } catch (error) {
      const failure = error instanceof ApiError ? error : new ApiError(0, 'NETWORK_ERROR', 'The cancellation outcome is uncertain.', [], true)
      setIssue(failure); setUncertain(failure.uncertain)
      if (failure.status === 409 || failure.status === 404) { setSelected(null); resource.reload() }
    } finally { locked.current = false; setPending(false) }
  }
  function reload() { setSelected(null); setUncertain(false); setIssue(null); resource.reload() }
  return <section className="bookings-page" aria-busy={resource.loading}>
    <div className="page-intro"><div><p className="eyebrow">Your time, well spent</p><h1>My Bookings</h1></div><Link className="button button-secondary" href="/events">Explore more evenings ↗</Link></div>
    <p className="muted history-note">Event details may change. Your ticket quantities and confirmed prices stay as booked.</p>
    {message && <Notice kind="success" focus>{message}</Notice>}
    {issue && !selected && <Notice focus>{issue.message}</Notice>}
    {resource.loading && <p role="status">Loading your bookings…</p>}
    {resource.error && <Notice><p>{resource.error.message}</p><button className="button button-secondary" onClick={resource.reload}>Try again</button></Notice>}
    {!resource.loading && !resource.error && !resource.data?.length && <div className="empty-state"><h2>Good plans are ahead.</h2><p>Your confirmed and cancelled bookings will live here. Find a little time for something new.</p><Link className="button" href="/events">Find an evening</Link></div>}
    {upcoming.length > 0 && <section aria-label="Upcoming confirmed bookings"><div className="section-rule"><h2>Coming up</h2><span>{upcoming.length} {upcoming.length === 1 ? 'plan' : 'plans'}</span></div>{upcoming.map(booking => <BookingRow key={booking.id} booking={booking} now={now} disabled={pending || resource.loading} onCancel={() => { setIssue(null); setSelected(booking) }} />)}</section>}
    {history.length > 0 && <section aria-label="Past and cancelled bookings"><div className="section-rule"><h2>Past & cancelled</h2><span>Your booking history</span></div>{history.map(booking => <BookingRow key={booking.id} booking={booking} now={now} disabled={pending} onCancel={() => undefined} />)}</section>}
    {selected && <Dialog title="Cancel this booking?" busy={pending} onClose={() => { if (!pending) { setSelected(null); setIssue(null) } }}>
      <p>Cancel {selected.tickets} {selected.tickets === 1 ? 'ticket' : 'tickets'} for <strong>{selected.event.name}</strong>? The seats will return to the programme. Your booking history will remain.</p>
      {!eligible && <Notice>This event has started. Cancellation is no longer available.</Notice>}
      {issue && <Notice focus><p>{uncertain ? 'The cancellation outcome is uncertain. Reload your bookings before trying again.' : issue.message}</p>{uncertain && <button className="button button-secondary" onClick={reload}>Reload bookings</button>}</Notice>}
      <div className="dialog-actions"><button className="button button-secondary" type="button" data-autofocus disabled={pending} onClick={() => setSelected(null)}>Keep booking</button><button className="button" type="button" disabled={pending || !eligible || uncertain} onClick={() => void cancel()}>{pending ? 'Cancelling…' : 'Cancel booking'}</button></div>
    </Dialog>}
  </section>
}
