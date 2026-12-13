import type { EventItem } from './types'

export function SeatingLabel({ event }: { event: EventItem }) {
  return <span className="seating-label">{event.seating_mode === 'reserved' ? 'Reserved seating' : 'General admission'}</span>
}

export function Availability({ event, started, detail = false }: { event: EventItem; started: boolean; detail?: boolean }) {
  const soldOut = event.available_seats === 0
  return <p className={`availability ${started || soldOut ? 'unavailable' : ''}`}>
    {started ? detail ? 'This event has started' : 'Started' : soldOut ? 'Sold out' : <>
      {event.available_seats} {event.available_seats === 1 ? event.seating_mode === 'reserved' ? 'seat' : 'ticket' : 'seats'} available
      {event.available_seats === 1 && <span className="last-place">{event.seating_mode === 'reserved' ? 'Last seat' : 'Last ticket'}</span>}
    </>}
  </p>
}

export function Capacity({ event, compact = false }: { event: EventItem; compact?: boolean }) {
  const booked = event.total_capacity - event.available_seats
  return <div className={`capacity ${compact ? 'capacity-compact' : ''}`}>
    {compact ? <p>{booked} booked / {event.total_capacity} capacity</p> : <dl className="capacity-counts">
      <div><dt>Total capacity</dt><dd>{event.total_capacity}</dd></div>
      <div><dt>Booked seats</dt><dd>{booked}</dd></div>
      <div><dt>Available seats</dt><dd>{event.available_seats}</dd></div>
    </dl>}
    {event.total_capacity > 0 && <meter min={0} max={event.total_capacity} value={booked} aria-label={`Booked capacity for ${event.name}`}>{booked} of {event.total_capacity} booked</meter>}
  </div>
}
