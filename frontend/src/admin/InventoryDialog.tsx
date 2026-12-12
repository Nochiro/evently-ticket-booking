import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../api'
import { useAuth } from '../auth/context'
import { quantity } from '../bookings/types'
import { Dialog } from '../components/Dialog'
import { Field } from '../components/Field'
import { Notice } from '../components/Notice'
import { decodeEvent } from '../events/types'
import type { EventItem } from '../events/types'

function emptyResponse(value: unknown): void { if (value !== undefined) throw new Error('Expected empty response') }
export function InventoryDialog({ event, action, onClose, onSaved, reload }: { event: EventItem; action: 'add' | 'delete'; onClose: () => void; onSaved: (message: string) => void; reload: () => void }) {
  const { api } = useAuth()
  const [seats, setSeats] = useState('')
  const [pending, setPending] = useState(false)
  const [invalid, setInvalid] = useState('')
  const [issue, setIssue] = useState<ApiError | null>(null)
  const locked = useRef(false), input = useRef<HTMLInputElement>(null)
  async function submit(submitEvent: FormEvent) {
    submitEvent.preventDefault()
    if (locked.current || issue?.uncertain) return
    const amount = quantity(seats)
    if (action === 'add' && !amount) { setInvalid('Enter a positive whole number, up to 2,147,483,647.'); input.current?.focus(); return }
    locked.current = true; setPending(true); setIssue(null)
    try {
      if (action === 'add') await api(`/api/events/${event.id}/add-seats`, decodeEvent, { method: 'POST', body: { seats: amount } })
      else await api(`/api/events/${event.id}`, emptyResponse, { method: 'DELETE' })
      onSaved(action === 'add' ? 'Seats added.' : 'Event deleted.')
    } catch (error) {
      setIssue(error instanceof ApiError ? error : new ApiError(0, 'NETWORK_ERROR', 'The outcome is uncertain. Reload before trying again.', [], true))
    } finally { locked.current = false; setPending(false) }
  }
  return <Dialog title={action === 'add' ? 'Make room for more.' : 'Delete this event?'} busy={pending} onClose={onClose}>
    <p><strong>{event.name}</strong></p>
    <p className="muted">{action === 'add' ? 'Add whole seats. Both capacity and availability increase together; confirmed bookings stay as they are.' : 'Only events with no booking history can be deleted. This cannot be undone.'}</p>
    {issue && <Notice focus><p>{issue.message}</p>{issue.uncertain && <><p>The changes may already be saved. Reload the programme before trying again.</p><button className="button button-secondary" onClick={reload}>Reload programme</button></>}</Notice>}
    <form onSubmit={submit} noValidate>
      {action === 'add' && <Field ref={input} data-autofocus id="add-seats" label="Seats to add" inputMode="numeric" value={seats} onChange={e => { setSeats(e.target.value); setInvalid('') }} error={invalid || undefined} disabled={pending} />}
      <div className="dialog-actions"><button className="button button-secondary" type="button" data-autofocus={action === 'delete' ? true : undefined} disabled={pending} onClick={onClose}>{action === 'delete' ? 'Keep event' : 'Keep capacity'}</button><button className="button" type="submit" disabled={pending || !!issue?.uncertain}>{pending ? 'Saving…' : action === 'add' ? 'Add seats' : 'Delete event'}</button></div>
    </form>
  </Dialog>
}
