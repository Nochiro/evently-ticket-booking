import { identifier, object, text } from '../api'
import { integer } from '../events/types'

export interface SeatReference { id: string; label: string }
export interface Seat extends SeatReference { row_number: number; seat_number: number; available: boolean }
export function seatReference(value: unknown): SeatReference {
  const item = object(value), label = text(item.label)
  if (!/^[A-Z]+[1-9]\d*$/.test(label)) throw new Error('Invalid seat label')
  return { id: identifier(item.id), label }
}
export function decodeSeats(value: unknown): Seat[] {
  if (!Array.isArray(value) || value.length > 2000) throw new Error('Invalid seating map')
  const result = value.map(value => {
    const item = object(value)
    if (typeof item.available !== 'boolean') throw new Error('Invalid seat status')
    return { ...seatReference(item), row_number: integer(item.row_number, 1), seat_number: integer(item.seat_number, 1), available: item.available }
  })
  if (new Set(result.map(seat => seat.id)).size !== result.length || new Set(result.map(seat => seat.label)).size !== result.length) throw new Error('Duplicate seat')
  return result
}
