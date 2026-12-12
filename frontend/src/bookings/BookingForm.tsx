import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../api'
import { useAuth } from '../auth/context'
import { Field } from '../components/Field'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import type { EventItem } from '../events/types'
import { money } from '../presentation'
import { decodeBooking, quantity, ticketTotal } from './types'
import type { Booking } from './types'

export function BookingForm({ event, now, refreshing, reload, onBooked }: {
  event: EventItem; now: number; refreshing: boolean; reload: () => void; onBooked: (booking: Booking) => void
}) {
  const { api } = useAuth()
  const [value, setValue] = useState('1')
  const [pending, setPending] = useState(false)
  const [issue, setIssue] = useState<ApiError | null>(null)
  const [invalid, setInvalid] = useState('')
  const [uncertain, setUncertain] = useState(false)
  const [serverStarted, setServerStarted] = useState(false)
  const locked = useRef(false), input = useRef<HTMLInputElement>(null)
  const tickets = quantity(value)
  const started = serverStarted || Date.parse(event.event_datetime) <= now
  const unavailable = started || event.available_seats === 0
  useEffect(() => { if (invalid) input.current?.focus() }, [invalid])

  async function submit(submitEvent: FormEvent) {
    submitEvent.preventDefault()
    if (locked.current || uncertain || unavailable || refreshing) return
    setIssue(null)
    if (!tickets) { setInvalid('Enter a positive whole number, up to 2,147,483,647.'); input.current?.focus(); return }
    if (tickets > event.available_seats) { setInvalid(`Only ${event.available_seats} seats are currently available.`); input.current?.focus(); return }
    setInvalid(''); locked.current = true; setPending(true)
    try {
      const result = await api(`/api/events/${event.id}/book`, decodeBooking, { method: 'POST', body: { tickets } })
      onBooked(result)
    } catch (error) {
      const failure = error instanceof ApiError ? error : new ApiError(0, 'NETWORK_ERROR', 'Your booking outcome is uncertain.', [], true)
      setIssue(failure); setUncertain(failure.uncertain)
      if (failure.code === 'EVENT_STARTED') setServerStarted(true)
      if (failure.status === 409) reload()
    } finally { locked.current = false; setPending(false) }
  }
  return <form onSubmit={submit} noValidate>
    <p className={`availability ${unavailable ? 'unavailable' : ''}`}>{started ? 'This event has started' : event.available_seats === 0 ? 'Sold out' : `${event.available_seats} seats available`}</p>
    {issue && <Notice focus><p>{uncertain ? 'Your booking outcome is uncertain. Check My Bookings before trying again.' : issue.code === 'INSUFFICIENT_SEATS' ? 'Availability changed. Check the latest seats before trying again.' : issue.message}</p>{uncertain && <Link href="/bookings">Check My Bookings</Link>}</Notice>}
    <div className="quantity-control">
      <button type="button" className="quantity-step" aria-label="Decrease tickets" disabled={pending || unavailable || !tickets || tickets <= 1} onClick={() => setValue(String(Math.max(1, (tickets ?? 1) - 1)))}>−</button>
      <Field ref={input} id="ticket-quantity" label="Tickets" type="text" inputMode="numeric" value={value} onChange={e => { setValue(e.target.value); setInvalid('') }} error={invalid || undefined} disabled={pending} />
      <button type="button" className="quantity-step" aria-label="Increase tickets" disabled={pending || unavailable || !tickets || tickets >= event.available_seats} onClick={() => setValue(String(Math.min(event.available_seats, (tickets ?? 1) + 1)))}>+</button>
    </div>
    <div className="total-line"><span>Estimated total</span><output htmlFor="ticket-quantity">{tickets ? money(ticketTotal(event.ticket_price, tickets)) : '—'}</output></div>
    <p className="fine-print">The server confirms availability and the final total when you book.</p>
    <button className="button w-full booking-submit" disabled={pending || unavailable || uncertain || refreshing} type="submit">{pending ? 'Confirming…' : unavailable ? 'Booking unavailable' : `Book ${tickets ?? ''} ${tickets === 1 ? 'ticket' : 'tickets'}`}</button>
    <p className="fine-print">A confirmed plan. No payment processing.</p>
  </form>
}
