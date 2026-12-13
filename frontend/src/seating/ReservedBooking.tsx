import { useEffect, useState } from 'react'
import { BookingForm } from '../bookings/BookingForm'
import type { BookingFormProps } from '../bookings/BookingForm'
import { Notice } from '../components/Notice'
import { useResource } from '../hooks/useResource'
import { decodeSeats } from './types'

export function ReservedBooking(props: BookingFormProps) {
  const map = useResource(`/api/events/${props.event.id}/seats`, decodeSeats)
  const [selected, setSelected] = useState<string[]>([])
  const [pending, setPending] = useState(false)
  const refreshMap = map.reload
  const refreshEvent = props.reload
  const available = (map.data ?? []).filter(seat => seat.available && selected.includes(seat.id))
  const lost = (map.data ?? []).filter(seat => !seat.available && selected.includes(seat.id))
  useEffect(() => {
    const refresh = () => { refreshMap(); refreshEvent() }
    window.addEventListener('focus', refresh)
    return () => window.removeEventListener('focus', refresh)
  }, [refreshMap, refreshEvent])
  const rows = [...new Set((map.data ?? []).map(seat => seat.row_number))]
  const disabled = pending || map.loading || !!map.error || props.event.available_seats === 0 || Date.parse(props.event.event_datetime) <= props.now
  const reload = () => { map.reload(); props.reload() }
  return <div className="reserved-booking" aria-busy={map.loading}>
    <p className="seating-note">Choose your place. Selecting a seat does not reserve it; availability is confirmed when you book.</p>
    {map.loading && <p role="status">Refreshing seat availability…</p>}
    {map.error && <Notice><p>{map.error.message}</p><button className="text-button" onClick={map.reload}>Refresh seats</button></Notice>}
    {lost.length > 0 && <Notice><p>No longer available: {lost.map(seat => seat.label).join(', ')}. Choose alternatives.</p></Notice>}
    {!!rows.length && <p className="layout-dimensions">{rows.length} rows · up to {props.event.seat_columns} seats per row</p>}
    <div className="seat-legend" aria-label="Seat states"><span><i className="seat-key" />Available</span><span><i className="seat-key selected" />Selected ✓</span><span><i className="seat-key booked" />Booked ×</span></div>
    <div className="seat-map" role="region" aria-label="Seat map, scroll horizontally for wider rows" tabIndex={0}>
      <div className="seat-stage">{['film', 'cinema'].includes(props.event.category.toLowerCase()) ? 'Screen / front' : 'Stage / front'}</div>
      {rows.map(row => <div className="seat-row" role="group" aria-label={`Row ${(map.data ?? []).find(seat => seat.row_number === row)!.label.replace(/\d+$/, '')}`} key={row}>
        <span className="seat-row-label" aria-hidden="true">{(map.data ?? []).find(seat => seat.row_number === row)!.label.replace(/\d+$/, '')}</span>
        {(map.data ?? []).filter(seat => seat.row_number === row).map(seat => {
          const chosen = available.some(item => item.id === seat.id)
          const state = !seat.available ? 'booked' : chosen ? 'selected' : 'available'
          return <button type="button" className={`seat ${state} ${seat.seat_number === Math.ceil((props.event.seat_columns ?? 1) / 2) + 1 ? 'after-aisle' : ''}`} key={seat.id} aria-label={`Seat ${seat.label}, ${state}`} aria-pressed={chosen} disabled={disabled || !seat.available} onClick={() => setSelected(chosen ? available.filter(item => item.id !== seat.id).map(item => item.id) : [...available.map(item => item.id), seat.id])}>{seat.seat_number}<span aria-hidden="true">{!seat.available ? '×' : chosen ? '✓' : ''}</span></button>
        })}
      </div>)}
    </div>
    <div className="seat-selection"><p role="status">{available.length} {available.length === 1 ? 'ticket' : 'tickets'} selected{available.length > 0 ? ` · ${available.map(seat => seat.label).join(', ')}` : ''}</p><button className="text-button" disabled={pending || !selected.length} onClick={() => setSelected([])}>Clear selection</button></div>
    <BookingForm {...props} selection={available} refreshing={props.refreshing || map.loading || !!map.error} reload={reload} onPending={setPending} />
  </div>
}
