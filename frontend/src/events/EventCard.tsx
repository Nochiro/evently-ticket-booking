import { Artwork } from '../components/Artwork'
import { Link } from '../components/Link'
import { navigate } from '../navigation'
import { datePart, eventTime, money } from '../presentation'
import type { EventItem } from './types'

export function EventCard({ event, featured, index, now }: { event: EventItem; featured?: boolean; index: number; now: number }) {
  const started = Date.parse(event.event_datetime) <= now
  const unavailable = started || event.available_seats === 0
  return <article aria-label={event.name} className={featured ? 'featured-event' : 'programme-row'}>
    <div className="event-art"><Artwork variant={index} /><span className="poster-tag">{event.category}</span></div>
    <div className="event-story">
      <div className="date-rail"><span>{datePart(event.event_datetime, 'month')}</span><strong>{datePart(event.event_datetime, 'day')}</strong><span>{datePart(event.event_datetime, 'weekday')}</span></div>
      <div className="event-copy">
        <p className="eyebrow">{featured ? 'Next on the programme' : event.category}</p>
        <h2><Link href={`/events/${event.id}`} aria-label={`Details for ${event.name}`}>{event.name}</Link></h2>
        <p className="event-venue">{event.venue}</p><p className="event-time">{eventTime(event.event_datetime)}</p>
        {featured && event.description && <p className="event-description">{event.description}</p>}
        <div className="event-bottom"><div><strong className="event-price">{money(event.ticket_price)}</strong><span className="per-ticket"> / ticket</span><p className={`availability ${unavailable ? 'unavailable' : ''}`}>{started ? 'Started' : event.available_seats === 0 ? 'Sold out' : `${event.available_seats} seats available`}</p></div>
          <button className="button" aria-label={`Book ${event.name}`} disabled={unavailable} onClick={() => navigate(`/events/${event.id}#tickets`)}>Book <span aria-hidden="true">↗</span></button>
        </div>
      </div>
    </div>
  </article>
}
