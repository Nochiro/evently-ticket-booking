import { identifier, object, text, timestamp } from '../api'

export interface EventSummary { id: string; event_code: string; name: string; venue: string; category: string; event_datetime: string }
export interface EventItem extends EventSummary { description: string | null; ticket_price: string; currency: 'INR'; total_capacity: number; available_seats: number; created_at: string; updated_at: string; seating_mode?: 'general_admission' | 'reserved'; seat_columns?: number | null }
export function integer(value: unknown, minimum = 0): number {
  if (typeof value !== 'number' || !Number.isInteger(value) || value < minimum || value > 2147483647) throw new Error('Invalid quantity')
  return value
}
export function decimal(value: unknown): string {
  const result = text(value)
  if (!/^\d+\.\d{2}$/.test(result)) throw new Error('Invalid money')
  return result
}
export function decodeSummary(value: unknown): EventSummary {
  const item = object(value)
  return { id: identifier(item.id), event_code: text(item.event_code), name: text(item.name), venue: text(item.venue), category: text(item.category), event_datetime: timestamp(item.event_datetime) }
}
export function decodeEvent(value: unknown): EventItem {
  const item = object(value)
  const total = integer(item.total_capacity), available = integer(item.available_seats)
  if (available > total || item.currency !== 'INR') throw new Error('Invalid event')
  const mode = item.seating_mode ?? 'general_admission'
  if (mode !== 'general_admission' && mode !== 'reserved') throw new Error('Invalid seating mode')
  const columns = mode === 'reserved' ? integer(item.seat_columns, 1) : null
  if (columns !== null && columns > 40) throw new Error('Invalid seating columns')
  return { ...decodeSummary(item), description: item.description === null ? null : text(item.description), ticket_price: decimal(item.ticket_price), currency: 'INR', total_capacity: total, available_seats: available, created_at: timestamp(item.created_at), updated_at: timestamp(item.updated_at), seating_mode: mode, seat_columns: columns }
}
export function decodeEvents(value: unknown): EventItem[] {
  if (!Array.isArray(value)) throw new Error('Invalid collection')
  return value.map(decodeEvent)
}
