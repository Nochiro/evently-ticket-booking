import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, request } from '../api'
import type { Decoder, RequestOptions } from '../api'
import { AuthContext } from './context'
import { decodeLogin, decodeUser } from './types'
import type { Session } from './types'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [notice, setNotice] = useState('')
  const current = useRef<Session | null>(null), generation = useRef(0)
  const clear = useCallback((expectedToken?: string) => {
    if (expectedToken && current.current?.token !== expectedToken) return
    generation.current++
    current.current = null; setSession(null)
    setNotice(expectedToken ? 'Your session expired. Sign in again to continue.' : 'You have signed out. Sign in to make your next plan.')
  }, [])
  const signIn = useCallback(async (email: string, password: string) => {
    const attempt = ++generation.current
    const login = await request('/api/auth/login', decodeLogin, { method: 'POST', body: { email, password } })
    const user = await request('/api/auth/me', decodeUser, {}, login.access_token)
    if (attempt !== generation.current) return
    const next = { token: login.access_token, user, expiresAt: Date.now() + login.expires_in * 1000 }
    current.current = next; setSession(next); setNotice('')
  }, [])
  const api = useCallback(async <T,>(path: string, decode: Decoder<T>, options: RequestOptions = {}): Promise<T> => {
    const token = current.current?.token
    try { return await request(path, decode, options, token) }
    catch (error) { if (error instanceof ApiError && error.status === 401 && token) clear(token); throw error }
  }, [clear])
  useEffect(() => {
    if (!session) return
    const token = session.token
    const timer = setTimeout(() => clear(token), Math.max(0, session.expiresAt - Date.now()))
    const refresh = () => {
      if (Date.now() >= session.expiresAt) { clear(token); return }
      void api('/api/auth/me', decodeUser).then(user => {
        if (current.current?.token !== token) return
        const next = { ...current.current, user }; current.current = next; setSession(next)
      }).catch(() => { /* A protected 401 clears auth; temporary refresh outages preserve it. */ })
    }
    window.addEventListener('focus', refresh)
    return () => { clearTimeout(timer); window.removeEventListener('focus', refresh) }
  }, [session, api, clear])
  const value = useMemo(() => ({ session, notice, signIn, signOut: () => clear(), api }), [session, notice, signIn, clear, api])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
