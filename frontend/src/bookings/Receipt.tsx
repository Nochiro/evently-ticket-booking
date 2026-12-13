import { useEffect, useRef } from 'react'
import { Link } from '../components/Link'
import { eventTime, money } from '../presentation'
import type { Booking } from './types'

export function Receipt({ booking }: { booking: Booking }) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => { heading.current?.focus(); window.scrollTo({ top: 0, behavior: 'instant' }) }, [])
  return <section className="confirmation-page">
    <p className="eyebrow">A plan to look forward to</p><h1 ref={heading} tabIndex={-1}>You're going.</h1>
    <p className="lede">A little anticipation looks good on you.</p>
    <article className="ticket-receipt" aria-label="Confirmed booking">
      <div className="receipt-event"><p className="eyebrow">Confirmed / {booking.event.category}</p><h2>{booking.event.name}</h2><p>{booking.event.venue}</p><p className="event-time">{eventTime(booking.event.event_datetime)}</p>{!!booking.seats?.length && <p className="confirmed-seats"><strong>Your seats</strong><span>{booking.seats.map(seat => seat.label).join(', ')}</span></p>}</div>
      <div className="receipt-stub"><dl className="receipt-values"><div><dt>Tickets</dt><dd>{booking.tickets}</dd></div><div><dt>Price per ticket</dt><dd>{money(booking.unit_price_snapshot)}</dd></div><div className="receipt-total"><dt>Confirmed total</dt><dd>{money(booking.total_price)}</dd></div></dl><p className="fine-print">No payment has been processed.</p></div>
      <div className="receipt-reference"><span className="eyebrow">Booking reference</span><code>{booking.id}</code><p className="fine-print">Booked {eventTime(booking.booked_at)}</p></div>
    </article>
    <div className="page-actions"><Link className="button" href="/bookings">View My Bookings</Link><Link className="button button-secondary" href="/events">Back to Explore</Link></div>
  </section>
}
