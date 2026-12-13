import { useEffect, useRef, useState } from 'react'
import { BookingForm } from '../bookings/BookingForm'
import { Receipt } from '../bookings/Receipt'
import type { Booking } from '../bookings/types'
import { Artwork } from '../components/Artwork'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import { useResource } from '../hooks/useResource'
import { useNow } from '../hooks/useNow'
import { eventTime, money } from '../presentation'
import { decodeEvent } from './types'
import { ReservedBooking } from '../seating/ReservedBooking'
import { Capacity, SeatingLabel } from './Availability'

function focusTickets() {
  const target = document.getElementById('ticket-quantity')
    ?? document.querySelector<HTMLElement>('#tickets .seat:not(:disabled)')
    ?? document.querySelector<HTMLElement>('#tickets .seat-map')
  target?.focus()
  document.getElementById('tickets')?.scrollIntoView({ block: 'start', behavior: 'auto' })
}

export function DetailPage({ id }: { id: string }) {
  const resource = useResource(`/api/events/${id}`, decodeEvent)
  const event = resource.data
  const now = useNow()
  const [confirmed, setConfirmed] = useState<Booking | null>(null)
  const focused = useRef(false)
  useEffect(() => {
    if (event && window.location.hash === '#tickets' && !focused.current) {
      focused.current = true
      focusTickets()
    }
  }, [event])
  if (confirmed) return <Receipt booking={confirmed} />
  if (!event) return <section className="empty-state"><h1>{resource.error?.status === 404 ? "This event isn't in the programme." : 'The evening ahead'}</h1>{resource.loading ? <p role="status">Loading event…</p> : <Notice><p>{resource.error?.message}</p><div className="page-actions">{resource.error?.status !== 404 && resource.error?.status !== 422 && <button className="button button-secondary" onClick={resource.reload}>Try again</button>}<Link href="/events">Back to Explore</Link></div></Notice>}</section>
  const BookingExperience = event.seating_mode === 'reserved' ? ReservedBooking : BookingForm
  return <section className="detail-page">
    <Link className="back-link" href="/events">← Back to the programme</Link>
    <div className="detail-layout"><div className="detail-story"><p className="eyebrow">{event.category} / {event.event_code}</p><h1>{event.name}</h1><p className="lede">{event.venue}</p><p className="event-time">{eventTime(event.event_datetime)}</p><SeatingLabel event={event} /><Artwork event={event} /><h2>Make a little time.</h2><p className="description">{event.description ?? 'The details are in the company you keep. Find the venue and time above.'}</p></div>
      <aside className={`ticket-panel ${event.seating_mode === 'reserved' ? 'reserved-panel' : ''}`} id="tickets" aria-labelledby="tickets-title"><p className="eyebrow">Your evening starts here</p><h2 id="tickets-title">Your tickets</h2><p className="ticket-price">{money(event.ticket_price)} <span>per ticket</span></p><Capacity event={event} /><BookingExperience event={event} now={now} refreshing={resource.loading} reload={resource.reload} onBooked={booking => { setConfirmed(booking); resource.reload() }} /></aside>
    </div>
    <div className="mobile-booking-bar"><div><strong>{money(event.ticket_price)}</strong><span>per ticket</span></div><button className="button" disabled={!event.available_seats || Date.parse(event.event_datetime) <= now} onClick={focusTickets}>Choose tickets</button></div>
  </section>
}
