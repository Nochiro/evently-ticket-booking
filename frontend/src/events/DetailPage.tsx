import { Artwork } from '../components/Artwork'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import { useResource } from '../hooks/useResource'
import { eventTime, money } from '../presentation'
import { decodeEvent } from './types'

export function DetailPage({ id }: { id: string }) {
  const resource = useResource(`/api/events/${id}`, decodeEvent)
  const event = resource.data
  if (!event) return <section><h1>The evening ahead</h1>{resource.loading ? <p role="status">Loading event…</p> : <Notice><p>{resource.error?.message}</p><Link href="/events">Back to Explore</Link></Notice>}</section>
  return <section className="detail-page">
    <Link className="back-link" href="/events">← Back to the programme</Link>
    <div className="detail-layout"><div className="detail-story"><p className="eyebrow">{event.category} / {event.event_code}</p><h1>{event.name}</h1><p className="lede">{event.venue}</p><p className="event-time">{eventTime(event.event_datetime)}</p><Artwork /><h2>Make a little time.</h2><p className="description">{event.description ?? 'The details are in the company you keep. Find the venue and time above.'}</p></div>
      <aside className="ticket-panel" aria-labelledby="tickets"><p className="eyebrow">Your evening starts here</p><h2 id="tickets" tabIndex={-1}>Tickets</h2><p className="ticket-price">{money(event.ticket_price)} <span>per ticket</span></p><p>{event.available_seats ? `${event.available_seats} seats available` : 'Sold out'}</p></aside>
    </div>
  </section>
}
