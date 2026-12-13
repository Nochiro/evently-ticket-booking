import { identifier, object, text, timestamp } from '../api'
export interface User { id: string; name: string; email: string; role: 'customer' | 'admin'; created_at: string }
export interface Session { csrfToken: string; user: User; expiresAt: number }
export function decodeSession(value: unknown): Session {
  const item = object(value), csrfToken = text(item.csrf_token)
  if (!csrfToken) throw new Error('Invalid session')
  return { csrfToken, user: decodeUser(item.user), expiresAt: Date.parse(timestamp(item.expires_at)) }
}
export function decodeUser(value: unknown): User {
  const item = object(value)
  if (item.role !== 'customer' && item.role !== 'admin') throw new Error('Invalid role')
  return { id: identifier(item.id), name: text(item.name), email: text(item.email), role: item.role, created_at: timestamp(item.created_at) }
}
