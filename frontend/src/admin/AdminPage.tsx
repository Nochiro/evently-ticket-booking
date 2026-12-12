import { useState } from 'react'
import { Field } from '../components/Field'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import { decodeEvents } from '../events/types'
import type { EventItem } from '../events/types'
import { useResource } from '../hooks/useResource'
import { eventTime, money } from '../presentation'
import { InventoryDialog } from './InventoryDialog'

export function AdminPage() {
  const resource = useResource('/api/events?scope=all', decodeEvents)
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<{ event: EventItem; action: 'add' | 'delete' } | null>(null)
  const [message, setMessage] = useState(() => {
    const notice: unknown = window.history.state?.notice
    return notice === 'Event created.' || notice === 'Event updated.' ? notice : ''
  })
  const events = (resource.data ?? []).filter(event => [event.name, event.event_code, event.venue, event.category].some(value => value.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase())))
  function reload() { setSelected(null); resource.reload() }
  return <section className="admin-page" aria-busy={resource.loading}>
    <div className="page-intro"><div><p className="eyebrow">Behind the good evenings</p><h1>Programme desk</h1></div><Link className="button" href="/admin/new">Create event <span aria-hidden="true">+</span></Link></div>
    <p className="muted">Every date, every detail. Upcoming and past events, together.</p>
    {message && <Notice kind="success" focus>{message}</Notice>}
    <div className="admin-toolbar"><Field id="admin-filter" label="Filter programme" placeholder="Event name, code, venue or category" value={search} onChange={e => setSearch(e.target.value)} /><span>{events.length} {events.length === 1 ? 'event' : 'events'}</span></div>
    {resource.loading && <p role="status">Loading the programme desk…</p>}
    {resource.error && <Notice><p>{resource.error.message}</p><button className="button button-secondary" onClick={resource.reload}>Try again</button></Notice>}
    {!resource.error && events.length > 0 && <table className="admin-table"><caption className="sr-only">Manage events, prices and capacity</caption><thead><tr><th scope="col">Event</th><th scope="col">When & where</th><th scope="col">Price</th><th scope="col">Seats</th><th scope="col">Manage</th></tr></thead><tbody>{events.map(event => <tr key={event.id}>
      <td data-label="Event"><Link className="table-event-name" href={`/events/${event.id}`}>{event.name}</Link><code>{event.event_code}</code><span className="table-category">{event.category}</span></td>
      <td data-label="When & where"><time dateTime={event.event_datetime}>{eventTime(event.event_datetime)}</time><span>{event.venue}</span></td>
      <td data-label="Price" className="table-price">{money(event.ticket_price)}</td>
      <td data-label="Seats">{event.available_seats} available / {event.total_capacity} total</td>
      <td data-label="Manage"><div className="table-actions"><Link href={`/admin/${event.id}/edit`} aria-label={`Edit ${event.name}`}>Edit</Link><button className="text-button" aria-label={`Add seats to ${event.name}`} disabled={resource.loading} onClick={() => setSelected({ event, action: 'add' })}>Add seats</button><button className="text-button danger-link" aria-label={`Delete ${event.name}`} disabled={resource.loading} onClick={() => setSelected({ event, action: 'delete' })}>Delete</button></div></td>
    </tr>)}</tbody></table>}
    {!resource.loading && !resource.error && !events.length && <div className="empty-state"><h2>{search ? 'No events match this filter.' : 'The next good plan starts here.'}</h2><p>{search ? 'Try another name, code, venue or category.' : 'Create your first event to begin the programme.'}</p></div>}
    {selected && <InventoryDialog event={selected.event} action={selected.action} onClose={() => setSelected(null)} reload={reload} onSaved={notice => { setSelected(null); setMessage(notice); resource.reload() }} />}
  </section>
}
