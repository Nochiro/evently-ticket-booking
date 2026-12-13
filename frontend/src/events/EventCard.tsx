import { Artwork } from '../components/Artwork'
import { Link } from '../components/Link'
import { navigate } from '../navigation'
import { datePart, eventTime, money } from '../presentation'
import type { EventItem } from './types'
import { Availability, Capacity, SeatingLabel } from './Availability'

export function EventCard({ event, featured, index, now }: { event: EventItem; featured?: boolean; index: number; now: number }) {
  const started = Date.parse(event.event_datetime) <= now
  const unavailable = started || event.available_seats === 0
  return <article aria-label={event.name} className={featured ? 'featured-event' : 'programme-row'}>
    <div className="event-art"><Artwork event={event} variant={index} /><span className="poster-tag">{event.category}</span></div>
    <div className="event-story">
      <div className="date-rail"><span>{datePart(event.event_datetime, 'month')}</span><strong>{datePart(event.event_datetime, 'day')}</strong><span>{datePart(event.event_datetime, 'weekday')}</span></div>
      <div className="event-copy">
        <p className="eyebrow">{featured ? 'Next on the programme' : event.category}</p>
        <h2><Link href={`/events/${event.id}`} aria-label={`Details for ${event.name}`}>{event.name}</Link></h2>
        <p className="event-venue">{event.venue}</p><p className="event-time">{eventTime(event.event_datetime)}</p>
        <SeatingLabel event={event} />
        {featured && event.description && <p className="event-description">{event.description}</p>}
        <div className="event-bottom"><div><strong className="event-price">{money(event.ticket_price)}</strong><span className="per-ticket"> / ticket</span><Availability event={event} started={started} /></div>
          <button className="button" aria-label={`Book ${event.name}`} disabled={unavailable} onClick={() => navigate(`/events/${event.id}#tickets`)}>{event.seating_mode === 'reserved' ? 'Choose seats' : 'Book tickets'} <span aria-hidden="true">↗</span></button>
        </div>
        <Capacity event={event} compact />
      </div>
    </div>
  </article>
}
