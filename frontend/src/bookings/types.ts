import { identifier, object, timestamp } from '../api'
import { decimal, decodeSummary, integer } from '../events/types'
import type { EventSummary } from '../events/types'
import { cents } from '../presentation'
import { seatReference } from '../seating/types'
import type { SeatReference } from '../seating/types'

export interface Booking {
  id: string; user_id: string; event_id: string; event: EventSummary; tickets: number
  unit_price_snapshot: string; total_price: string; currency: 'INR'
  booked_at: string; status: 'confirmed' | 'cancelled'; cancelled_at: string | null
  seats?: SeatReference[]
}
export function decodeBooking(value: unknown): Booking {
  const item = object(value)
  if (item.status !== 'confirmed' && item.status !== 'cancelled' || item.currency !== 'INR') throw new Error('Invalid booking')
  const tickets = integer(item.tickets, 1), unit = decimal(item.unit_price_snapshot), total = decimal(item.total_price)
  const event = decodeSummary(item.event), eventId = identifier(item.event_id)
  const cancelled = item.cancelled_at === null ? null : timestamp(item.cancelled_at)
  const booked = timestamp(item.booked_at)
  const seats = item.seats === undefined ? [] : Array.isArray(item.seats) ? item.seats.map(seatReference) : null
  if (!seats || seats.length > 0 && seats.length !== tickets || new Set(seats.map(seat => seat.id)).size !== seats.length) throw new Error('Invalid booked seats')
  if (event.id !== eventId || cents(unit) * BigInt(tickets) !== cents(total) || (item.status === 'cancelled') !== (cancelled !== null) || cancelled && Date.parse(cancelled) < Date.parse(booked)) throw new Error('Invalid history')
  return { id: identifier(item.id), user_id: identifier(item.user_id), event_id: eventId, event,
    tickets, unit_price_snapshot: unit, total_price: total, currency: 'INR', booked_at: booked, status: item.status, cancelled_at: cancelled, seats }
}
export function decodeBookings(value: unknown): Booking[] {
  if (!Array.isArray(value)) throw new Error('Invalid history')
  return value.map(decodeBooking)
}
export function quantity(value: string, minimum = 1): number | null {
  const parsed = Number(value)
  return /^\d+$/.test(value) && Number.isInteger(parsed) && parsed >= minimum && parsed <= 2147483647 ? parsed : null
}
export function ticketTotal(price: string, tickets: number): string {
  const amount = cents(price) * BigInt(tickets)
  return `${amount / 100n}.${String(amount % 100n).padStart(2, '0')}`
}
