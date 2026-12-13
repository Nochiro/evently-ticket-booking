import { quantity } from '../bookings/types'
import type { EventItem } from '../events/types'
import { cents } from '../presentation'

export interface EventDraft { event_code: string; name: string; venue: string; category: string; description: string; event_datetime: string; ticket_price: string; available_seats: string; seating_mode: 'general_admission' | 'reserved'; rows: string; columns: string }
export function istInput(value: string): string { return new Date(Date.parse(value) + 19800000).toISOString().slice(0, 23) }
export function fromIst(value: string): string {
  if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d{1,3})?)?$/.test(value)) throw new Error('Invalid time')
  return new Date(`${value}+05:30`).toISOString()
}
export function draftFor(event: EventItem | null): EventDraft {
  return event ? { event_code: event.event_code, name: event.name, venue: event.venue, category: event.category, description: event.description ?? '', event_datetime: istInput(event.event_datetime), ticket_price: event.ticket_price, available_seats: '', seating_mode: event.seating_mode ?? 'general_admission', rows: '', columns: '' } : { event_code: '', name: '', venue: '', category: '', description: '', event_datetime: '', ticket_price: '', available_seats: '', seating_mode: 'general_admission', rows: '6', columns: '8' }
}
export function eventPayload(draft: EventDraft, event: EventItem | null) {
  const errors: Record<string, string> = {}, body: Record<string, string | number | null | { rows: number; columns: number }> = {}
  const limits = { event_code: 40, name: 160, venue: 200, category: 60 }
  for (const [key, maximum] of Object.entries(limits) as [keyof typeof limits, number][]) {
    const value = key === 'event_code' ? draft[key].trim().toUpperCase() : draft[key].trim()
    if (!value || [...value].length > maximum) errors[key] = `Use 1–${maximum} characters.`
    if (!event || value !== event[key]) body[key] = value
  }
  if ([...draft.description].length > 5000) errors.description = 'Use at most 5,000 characters.'
  if (!event || draft.description !== (event.description ?? '')) body.description = draft.description || null
  if (!event || draft.ticket_price !== event.ticket_price) {
    try { if (cents(draft.ticket_price) > 9999999999n) throw new Error('Price too large'); body.ticket_price = draft.ticket_price }
    catch { errors.ticket_price = 'Use a price from 0 to 99,999,999.99, with at most two decimal places.' }
  }
  const scheduleLocked = !!event && event.total_capacity > event.available_seats
  if (!scheduleLocked && (!event || draft.event_datetime !== istInput(event.event_datetime))) {
    try { const value = fromIst(draft.event_datetime); if (Date.parse(value) <= Date.now()) throw new Error('Past event'); body.event_datetime = value }
    catch { errors.event_datetime = 'Choose a valid future date and time in IST.' }
  }
  if (!event) {
    if (draft.seating_mode === 'reserved') {
      const rows = quantity(draft.rows), columns = quantity(draft.columns)
      if (!rows || rows > 50) errors.rows = 'Use 1–50 whole rows.'
      if (!columns || columns > 40) errors.columns = 'Use 1–40 whole seats per row.'
      if (rows && columns && rows <= 50 && columns <= 40) { body.seating_mode = 'reserved'; body.seating_layout = { rows, columns }; body.available_seats = rows * columns }
    } else {
      const seats = quantity(draft.available_seats, 0)
      if (seats === null) errors.available_seats = 'Use a whole number from 0 to 2,147,483,647.'
      else body.available_seats = seats
    }
  }
  return { body, errors }
}
