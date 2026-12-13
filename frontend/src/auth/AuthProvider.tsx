import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, request } from '../api'
import type { Decoder, RequestOptions } from '../api'
import { AuthContext } from './context'
import { decodeSession } from './types'
import type { Session } from './types'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [notice, setNotice] = useState('')
  const [restoring, setRestoring] = useState(true), [restoreError, setRestoreError] = useState('')
  const [signingOut, setSigningOut] = useState(false)
  const current = useRef<Session | null>(null), generation = useRef(0), logoutPending = useRef(false)
  const accept = useCallback((next: Session | null) => { current.current = next; setSession(next) }, [])
  const clear = useCallback((expectedCsrf: string) => {
    if (current.current?.csrfToken !== expectedCsrf) return
    generation.current++; accept(null)
    setNotice('Your session expired. Sign in again to continue.')
  }, [accept])
  const readSession = useCallback(() => {
    const attempt = ++generation.current
    return request('/api/auth/session', decodeSession).then(next => {
      if (attempt === generation.current) accept(next)
    }).catch(error => {
      if (attempt !== generation.current) return
      if (error instanceof ApiError && error.status === 401) accept(null)
      else setRestoreError('We could not restore your session. Check your connection and try again.')
    }).finally(() => { if (attempt === generation.current) setRestoring(false) })
  }, [accept])
  const restore = useCallback(() => {
    setRestoring(true); setRestoreError('')
    return readSession()
  }, [readSession])
  const invalidate = useCallback(() => { generation.current++ }, [])
  useEffect(() => {
    void readSession()
    return invalidate
  }, [readSession, invalidate])
  const signIn = useCallback(async (email: string, password: string) => {
    const attempt = ++generation.current
    await request('/api/auth/session', decodeSession, { method: 'POST', body: { email, password } })
    const next = await request('/api/auth/session', decodeSession)
    if (attempt !== generation.current) return
    accept(next); setNotice('')
  }, [accept])
  const signOut = useCallback(async () => {
    if (logoutPending.current || !current.current) return
    logoutPending.current = true; setSigningOut(true)
    const attempt = ++generation.current, csrf = current.current.csrfToken
    try {
      await request('/api/auth/session', () => undefined, { method: 'DELETE' }, csrf)
      if (attempt !== generation.current) return
      accept(null); setNotice('You have signed out. Sign in to make your next plan.')
    } catch {
      if (attempt === generation.current) setNotice('Sign out could not be confirmed. Try signing out again before leaving this browser.')
    } finally { logoutPending.current = false; setSigningOut(false) }
  }, [accept])
  const api = useCallback(async <T,>(path: string, decode: Decoder<T>, options: RequestOptions = {}): Promise<T> => {
    const csrf = current.current?.csrfToken, attempt = generation.current
    try { return await request(path, decode, options, csrf) }
    catch (error) { if (error instanceof ApiError && error.status === 401 && csrf && attempt === generation.current) clear(csrf); throw error }
  }, [clear])
  useEffect(() => {
    if (!session) return
    const csrf = session.csrfToken
    const timer = setTimeout(() => clear(csrf), Math.max(0, session.expiresAt - Date.now()))
    const refresh = () => {
      if (logoutPending.current) return
      if (Date.now() >= session.expiresAt) { clear(csrf); return }
      const attempt = generation.current
      void api('/api/auth/session', decodeSession).then(next => {
        if (attempt === generation.current && current.current?.csrfToken === csrf) accept(next)
      }).catch(() => { /* A 401 clears auth; temporary read failures preserve it. */ })
    }
    window.addEventListener('focus', refresh)
    return () => { clearTimeout(timer); window.removeEventListener('focus', refresh) }
  }, [session, api, clear, accept])
  const value = useMemo(() => ({ session, notice, restoring, restoreError, restore, signingOut, signIn, signOut, api }), [session, notice, restoring, restoreError, restore, signingOut, signIn, signOut, api])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
