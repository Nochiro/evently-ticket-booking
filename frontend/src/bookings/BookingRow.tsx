import { Link } from '../components/Link'
import { datePart, eventTime, money } from '../presentation'
import type { Booking } from './types'

export function BookingRow({ booking, now, disabled, onCancel }: { booking: Booking; now: number; disabled: boolean; onCancel: () => void }) {
  const eligible = booking.status === 'confirmed' && Date.parse(booking.event.event_datetime) > now
  return <article className="booking-row" aria-label={`Booking ${booking.id}`}>
    <div className="date-rail"><span>{datePart(booking.event.event_datetime, 'month')}</span><strong>{datePart(booking.event.event_datetime, 'day')}</strong><span>{datePart(booking.event.event_datetime, 'weekday')}</span></div>
    <div className="booking-story"><span className={`status-label status-${booking.status}`}>{booking.status === 'confirmed' ? 'Confirmed' : 'Cancelled'}</span><h3><Link href={`/events/${booking.event_id}`}>{booking.event.name}</Link></h3><p>{booking.event.venue}</p><p className="event-time">{eventTime(booking.event.event_datetime)}</p><p className="booking-reference">Reference <code>{booking.id}</code></p></div>
    <div className="booking-amount"><strong>{money(booking.total_price)}</strong><p>{booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} · {money(booking.unit_price_snapshot)} each</p>{!!booking.seats?.length && <p>Seats {booking.seats.map(seat => seat.label).join(', ')}</p>}{eligible && <button className="text-button danger-link" aria-label={`Cancel booking ${booking.id}`} disabled={disabled} onClick={onCancel}>Cancel booking</button>}</div>
  </article>
}
