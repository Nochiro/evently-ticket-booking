import { identifier, object, text, timestamp } from '../api'
export interface User { id: string; name: string; email: string; role: 'customer' | 'admin'; created_at: string }
export interface Login { access_token: string; expires_in: number; user: User }
export interface Session { token: string; user: User; expiresAt: number }
export function decodeUser(value: unknown): User {
  const item = object(value)
  if (item.role !== 'customer' && item.role !== 'admin') throw new Error('Invalid role')
  return { id: identifier(item.id), name: text(item.name), email: text(item.email), role: item.role, created_at: timestamp(item.created_at) }
}
export function decodeLogin(value: unknown): Login {
  const item = object(value)
  if (item.token_type !== 'bearer' || typeof item.expires_in !== 'number' || !Number.isInteger(item.expires_in) || item.expires_in <= 0 || !text(item.access_token)) throw new Error('Invalid session')
  return { access_token: text(item.access_token), expires_in: item.expires_in, user: decodeUser(item.user) }
}
