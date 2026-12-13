import { createContext, useContext } from 'react'
import type { Decoder, RequestOptions } from '../api'
import type { Session } from './types'
interface Authentication { session: Session | null; notice: string; restoring: boolean; restoreError: string; restore: () => Promise<void>; signingOut: boolean; signIn: (email: string, password: string) => Promise<void>; signOut: () => Promise<void>; api: <T>(path: string, decode: Decoder<T>, options?: RequestOptions) => Promise<T> }
export const AuthContext = createContext<Authentication | null>(null)
export function useAuth() { const auth = useContext(AuthContext); if (!auth) throw new Error('Authentication provider is missing'); return auth }
