export type Decoder<T> = (value: unknown) => T
export interface RequestOptions { method?: 'GET' | 'POST' | 'PUT' | 'DELETE'; body?: unknown; signal?: AbortSignal }
export interface FieldError { field: string; message: string }
const messages: Record<string, string> = {
  INVALID_CREDENTIALS: 'Email or password is incorrect.',
  EMAIL_EXISTS: 'An account with this email already exists. Sign in instead.',
  UNAUTHENTICATED: 'Your session expired. Sign in again to continue.',
  CSRF_REJECTED: 'Your browser session could not be verified. Refresh the page before trying again.',
  FORBIDDEN: 'You do not have permission to do that.',
  NOT_FOUND: 'We could not find what you were looking for.',
  VALIDATION_ERROR: 'Please check the highlighted fields.',
  INVALID_RANGE: 'Check the order of your date and price ranges.',
  TEMPORARILY_UNAVAILABLE: 'The service is temporarily unavailable. Please try again shortly.',
  INSUFFICIENT_SEATS: 'Availability changed. Check the latest seats before trying again.',
  EVENT_STARTED: 'This event has started. Booking and cancellation are no longer available.',
  ALREADY_CANCELLED: 'This booking has already been cancelled. Your latest history is shown below.',
  EVENT_CODE_EXISTS: 'An event with this code already exists. Choose another code.',
  EVENT_HAS_BOOKINGS: 'This event has booking history and cannot be deleted.',
  SCHEDULE_LOCKED: 'Confirmed bookings lock the schedule. Other changes were not saved.',
  CAPACITY_LIMIT: 'The resulting capacity exceeds the supported limit.',
  SEATS_UNAVAILABLE: 'Some selected seats have been booked. Review the refreshed map and choose alternatives.',
  INVALID_SEATS: 'Check that your selected seats belong to this event and match your ticket count.',
  SEATING_LIMIT: 'Reserved seating supports at most 2,000 numbered places.',
}
export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, message: string, readonly fields: FieldError[] = [], readonly uncertain = false) { super(message) }
}
export function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid response')
  return value as Record<string, unknown>
}
export function text(value: unknown): string {
  if (typeof value !== 'string') throw new Error('Invalid response')
  return value
}
export function timestamp(value: unknown): string {
  const result = text(value)
  if (!/(Z|[+-]\d{2}:\d{2})$/.test(result) || !Number.isFinite(Date.parse(result))) throw new Error('Invalid response')
  return result
}
export function identifier(value: unknown): string {
  const result = text(value)
  if (!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(result)) throw new Error('Invalid response')
  return result
}
export async function request<T>(path: string, decode: Decoder<T>, options: RequestOptions = {}, csrfToken?: string): Promise<T> {
  const method = options.method ?? 'GET', mutation = method !== 'GET'
  const headers = new Headers({ Accept: 'application/json' })
  if (csrfToken && mutation) headers.set('X-CSRF-Token', csrfToken)
  if (options.body !== undefined) headers.set('Content-Type', 'application/json')
  const controller = new AbortController(), abort = () => controller.abort()
  options.signal?.addEventListener('abort', abort, { once: true })
  if (options.signal?.aborted) controller.abort()
  const timer = setTimeout(abort, 12000)
  try {
    let response: Response
    try { response = await fetch(path, { method, headers, signal: controller.signal, credentials: 'include', ...(options.body === undefined ? {} : { body: JSON.stringify(options.body) }) }) }
    catch (error) {
      if (options.signal?.aborted) throw error
      throw new ApiError(0, 'NETWORK_ERROR', mutation ? 'The outcome is uncertain. Check your records before trying again.' : 'We could not reach Evently. Check your connection and try again.', [], mutation)
    }
    let data: unknown
    try { data = response.status === 204 ? undefined : await response.json() }
    catch { throw new ApiError(response.status, 'INVALID_RESPONSE', 'The service returned an unreadable response.', [], mutation) }
    if (!response.ok) {
      let code = 'INTERNAL_ERROR', fields: FieldError[] = []
      try { const error = object(object(data).error); code = text(error.code); if (Array.isArray(error.fields)) fields = error.fields.map(value => ({ field: text(object(value).field), message: 'Please check this field.' })) } catch { /* Never render raw proxy or driver diagnostics. */ }
      throw new ApiError(response.status, code, messages[code] ?? (response.status >= 500 ? 'Something went wrong. Please check your records before trying again.' : 'We could not complete this request.'), fields, mutation && response.status >= 500 && response.status !== 503)
    }
    try { return decode(data) } catch { throw new ApiError(response.status, 'INVALID_RESPONSE', 'The service returned an unreadable response.', [], mutation) }
  } finally { clearTimeout(timer); options.signal?.removeEventListener('abort', abort) }
}
