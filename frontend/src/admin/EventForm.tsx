import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../api'
import { useAuth } from '../auth/context'
import { Field } from '../components/Field'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import { decodeEvent } from '../events/types'
import type { EventItem } from '../events/types'
import { useResource } from '../hooks/useResource'
import { navigate } from '../navigation'
import { eventTime } from '../presentation'
import { draftFor, eventPayload, fromIst, istInput } from './form-values'
import type { EventDraft } from './form-values'

export function EditEventPage({ id }: { id: string }) {
  const resource = useResource(`/api/events/${id}`, decodeEvent)
  if (!resource.data) return <section><h1>Edit event</h1>{resource.loading ? <p role="status">Loading event…</p> : <Notice><p>{resource.error?.message}</p><div className="page-actions"><button className="button button-secondary" onClick={resource.reload}>Try again</button><Link href="/admin">Back to the programme desk</Link></div></Notice>}</section>
  return <EventForm event={resource.data} refreshing={resource.loading} reload={resource.reload} />
}

export function EventForm({ event, reload, refreshing = false }: { event: EventItem | null; reload?: () => void; refreshing?: boolean }) {
  const { api } = useAuth()
  const [draft, setDraft] = useState<EventDraft>(() => draftFor(event))
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [issue, setIssue] = useState<ApiError | null>(null)
  const [pending, setPending] = useState(false)
  const [unchanged, setUnchanged] = useState(false)
  const locked = useRef(false)
  const scheduleLocked = !!event && event.total_capacity > event.available_seats
  useEffect(() => { const first = Object.keys(errors)[0]; if (first) document.getElementById(`editor-${first}`)?.focus() }, [errors])
  const change = (key: keyof EventDraft, value: string) => setDraft(previous => ({ ...previous, [key]: value }))
  let preview = ''
  try { if (draft.event_datetime) preview = eventTime(fromIst(scheduleLocked ? istInput(event!.event_datetime) : draft.event_datetime)) } catch { /* Validation is shown after submit. */ }
  async function submit(submitEvent: FormEvent) {
    submitEvent.preventDefault()
    if (locked.current || issue?.uncertain || refreshing) return
    const validation = eventPayload(draft, event)
    setErrors(validation.errors); setIssue(null); setUnchanged(false)
    if (Object.keys(validation.errors).length) return
    if (!Object.keys(validation.body).length) { setUnchanged(true); return }
    locked.current = true; setPending(true)
    try {
      await api(event ? `/api/events/${event.id}` : '/api/events', decodeEvent, { method: event ? 'PUT' : 'POST', body: validation.body })
      navigate('/admin', false, { notice: event ? 'Event updated.' : 'Event created.' })
    } catch (error) {
      const failure = error instanceof ApiError ? error : new ApiError(0, 'NETWORK_ERROR', 'The outcome is uncertain. Reload the event before trying again.', [], true)
      setIssue(failure)
      setErrors(Object.fromEntries(failure.fields.map(field => [field.field, field.message])))
      if (failure.code === 'SCHEDULE_LOCKED') reload?.()
    } finally { locked.current = false; setPending(false) }
  }
  return <section className="event-editor">
    <Link className="back-link" href="/admin">← Back to the programme desk</Link>
    <div className="editor-intro"><p className="eyebrow">{event ? 'Keep the details considered' : 'A new entry in the programme'}</p><h1>{event ? 'Edit the evening.' : 'Put something good on the calendar.'}</h1><p className="muted">Clear details make good plans. {event ? 'Change only what needs changing.' : 'Everything your guests need, in one place.'}</p></div>
    {issue && <Notice focus={!Object.keys(errors).length}><p>{issue.message}</p>{issue.uncertain && <><p>The outcome may be uncertain. Review the programme before submitting again.</p><Link href="/admin">Review the programme</Link></>}</Notice>}
    {unchanged && <Notice kind="success">No changes to save.</Notice>}
    <form onSubmit={submit} noValidate>
      <fieldset disabled={pending}>
        <div className="editor-section"><div className="editor-section-label"><span>01</span><h2>The essentials</h2></div><div className="editor-fields two-columns">
          <Field id="editor-event_code" label="Event code" value={draft.event_code} onChange={e => change('event_code', e.target.value)} error={errors.event_code} hint="A unique code, up to 40 characters." />
          <Field id="editor-category" label="Category" value={draft.category} onChange={e => change('category', e.target.value)} error={errors.category} />
          <div className="span-two"><Field id="editor-name" label="Event name" value={draft.name} onChange={e => change('name', e.target.value)} error={errors.name} /></div>
          <div className="span-two"><Field id="editor-venue" label="Venue" value={draft.venue} onChange={e => change('venue', e.target.value)} error={errors.venue} /></div>
          <div className="field span-two"><label htmlFor="editor-description">Description (optional)</label><textarea id="editor-description" rows={5} value={draft.description} onChange={e => change('description', e.target.value)} aria-invalid={!!errors.description} aria-describedby={errors.description ? 'editor-description-error' : undefined} />{errors.description && <p className="field-error" id="editor-description-error">{errors.description}</p>}</div>
        </div></div>
        <div className="editor-section"><div className="editor-section-label"><span>02</span><h2>Time & tickets</h2></div><div className="editor-fields two-columns">
          <div className="span-two"><Field id="editor-event_datetime" label="Event date & time (IST)" type="datetime-local" step="0.001" value={scheduleLocked ? istInput(event!.event_datetime) : draft.event_datetime} onChange={e => change('event_datetime', e.target.value)} disabled={scheduleLocked} error={errors.event_datetime} hint="India Standard Time · UTC+05:30" />{preview && <p className="time-preview">{preview}</p>}{scheduleLocked && <p className="field-hint">Confirmed bookings lock the schedule. Other metadata can still be edited.</p>}</div>
          <Field id="editor-ticket_price" label="Ticket price (INR)" inputMode="decimal" value={draft.ticket_price} onChange={e => change('ticket_price', e.target.value)} error={errors.ticket_price} hint="Exact amount; two decimal places at most. Free events can use 0." />
          {!event && <><div className="field span-two"><label htmlFor="booking-mode">Booking mode</label><select id="booking-mode" value={draft.seating_mode} onChange={e => setDraft(previous => ({ ...previous, seating_mode: e.target.value === 'reserved' ? 'reserved' : 'general_admission' }))}><option value="general_admission">General admission · quantity only</option><option value="reserved">Reserved seating · numbered places</option></select><p className="field-hint">Choose the simpler quantity experience or an assigned rows-and-columns map. Mode stays fixed after creation.</p></div>{draft.seating_mode === 'reserved' ? <><Field id="editor-rows" label="Rows" inputMode="numeric" value={draft.rows} onChange={e => change('rows', e.target.value)} error={errors.rows} hint="1–50 rows" /><Field id="editor-columns" label="Seats per row" inputMode="numeric" value={draft.columns} onChange={e => change('columns', e.target.value)} error={errors.columns} hint="1–40 seats; maximum 2,000 per event" /><p className="time-preview span-two">{Number(draft.rows) * Number(draft.columns) || 0} numbered seats · A1 onwards</p></> : <Field id="editor-available_seats" label="Initial capacity" inputMode="numeric" value={draft.available_seats} onChange={e => change('available_seats', e.target.value)} error={errors.available_seats} hint="Whole seats only. Zero creates a sold-out event." />}</>}
          {event && <p className="field-hint span-two">Existing bookings keep their original prices. To increase capacity, use Add seats from the programme desk.</p>}
        </div></div>
        <div className="editor-actions"><button className="button" disabled={pending || !!issue?.uncertain || refreshing} type="submit">{pending ? 'Saving…' : event ? 'Save changes' : 'Create event'}</button><Link href="/admin">Back without saving</Link></div>
      </fieldset>
    </form>
  </section>
}
