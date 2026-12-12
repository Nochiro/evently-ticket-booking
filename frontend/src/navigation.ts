import { useSyncExternalStore } from 'react'
const subscribe = (listener: () => void) => { window.addEventListener('popstate', listener); return () => window.removeEventListener('popstate', listener) }
const snapshot = () => window.location.pathname + window.location.search + window.location.hash
export function useLocation() { return useSyncExternalStore(subscribe, snapshot) }
export function navigate(path: string, replace = false, state?: { notice: string }) {
  const url = new URL(path, window.location.origin)
  if (url.origin !== window.location.origin) return
  window.history[replace ? 'replaceState' : 'pushState'](state ?? {}, '', url.pathname + url.search + url.hash)
  window.dispatchEvent(new PopStateEvent('popstate'))
}
export function safeDestination(value: string | null) {
  if (!value?.startsWith('/') || value.startsWith('//')) return '/events'
  const url = new URL(value, window.location.origin)
  if (url.origin !== window.location.origin || ['/login', '/register', '/'].includes(url.pathname)) return '/events'
  return url.pathname + url.search + url.hash
}
