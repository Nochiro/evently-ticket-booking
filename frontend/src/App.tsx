import { useEffect, useRef } from 'react'
import { AuthProvider } from './auth/AuthProvider'
import { AuthPage } from './auth/AuthPage'
import { useAuth } from './auth/context'
import { Header } from './components/Header'
import { Link } from './components/Link'
import { navigate, safeDestination, useLocation } from './navigation'
import { ExplorePage } from './events/ExplorePage'
import { DetailPage } from './events/DetailPage'
import { BookingsPage } from './bookings/BookingsPage'
import { AdminPage } from './admin/AdminPage'
import { EditEventPage, EventForm } from './admin/EventForm'
import { Notice } from './components/Notice'

function ProtectedPage({ path, administrator }: { path: string; administrator: boolean }) {
  if (path.startsWith('/admin') && !administrator) {
    return <section className="empty-state"><p className="eyebrow">403 / No access</p><h1>This area is for administrators.</h1><p>Your account can discover events and manage its own bookings.</p><Link className="button" href="/events">Explore events</Link></section>
  }
  if (path === '/admin/new') return <EventForm event={null} />
  if (/^\/admin\/[^/]+\/edit$/.test(path)) return <EditEventPage key={path} id={path.split('/')[2]!} />
  if (path === '/admin') return <AdminPage />
  if (path === '/bookings') return <BookingsPage />
  if (path.startsWith('/events/')) return <DetailPage key={path} id={path.slice('/events/'.length)} />
  if (['/events', '/', '/login', '/register'].includes(path)) {
    return <ExplorePage search={path === '/events' ? window.location.search : ''} />
  }
  return <section className="empty-state"><p className="eyebrow">404 / A different plan</p><h1>That page isn't in the programme.</h1><p>Follow a fresh path back to the upcoming events.</p><Link className="button" href="/events">Back to Explore</Link></section>
}

function Product() {
  const location = useLocation()
  const path = location.split('?')[0]!.split('#')[0]!
  const { session, notice, restoring, restoreError, restore } = useAuth()
  const publicPath = path === '/login' || path === '/register'
  const previous = useRef(path)
  useEffect(() => {
    if (restoring || restoreError) return
    if (!session && !publicPath) navigate(`/login?next=${encodeURIComponent(location === '/' ? '/events' : location)}`, true)
    if (session && (publicPath || path === '/')) navigate(safeDestination(new URLSearchParams(window.location.search).get('next')), true)
    if (previous.current !== path) {
      document.getElementById('main-content')?.focus()
      window.scrollTo({ top: 0, behavior: 'instant' })
      previous.current = path
    }
  }, [session, restoring, restoreError, publicPath, path, location])
  return <div className="site-shell">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <Header path={path} />
    <main id="main-content" tabIndex={-1}>
      {session && notice && <Notice>{notice}</Notice>}
      {restoring ? <p role="status">Restoring your session…</p>
        : restoreError ? <section className="empty-state"><h1>Let’s reconnect.</h1><Notice>{restoreError}</Notice><button className="button" onClick={() => void restore()}>Try again</button></section>
        : session
        ? <ProtectedPage path={path} administrator={session.user.role === 'admin'} />
        : <AuthPage key={path === '/register' ? 'register' : 'login'} register={path === '/register'} next={new URLSearchParams(window.location.search).get('next')} />}
    </main>
    <footer className="site-footer"><p>Good plans start here.</p><p>Evently · Time well spent</p></footer>
  </div>
}
export default function App() { return <AuthProvider><Product /></AuthProvider> }
