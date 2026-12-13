import { useRef, useState } from 'react'
import { useAuth } from '../auth/context'
import { Link } from './Link'

export function Header({ path }: { path: string }) {
  const { session, signOut, signingOut } = useAuth()
  const [open, setOpen] = useState(false)
  const toggle = useRef<HTMLButtonElement>(null), nav = useRef<HTMLElement>(null)
  return <header className="site-header flex items-center justify-between">
    <Link className="wordmark" href="/" aria-label="Evently home">evently<span aria-hidden="true">.</span></Link>
    {session ? <>
      <button ref={toggle} className="menu-toggle text-button" type="button" aria-expanded={open} aria-controls="site-navigation" onClick={() => {
        setOpen(!open)
        if (!open) requestAnimationFrame(() => nav.current?.querySelector('a')?.focus())
      }}>{open ? 'Close menu' : 'Menu'}</button>
      <nav ref={nav} id="site-navigation" aria-label="Main navigation" className={`navigation ${open ? 'is-open' : ''}`} onKeyDown={e => {
        if (e.key === 'Escape' && open) { setOpen(false); toggle.current?.focus() }
      }}>
        <Link href="/events" aria-current={path === '/events' || path.startsWith('/events/') ? 'page' : undefined} onClick={() => setOpen(false)}>Explore</Link>
        <Link href="/bookings" aria-current={path === '/bookings' ? 'page' : undefined} onClick={() => setOpen(false)}>My Bookings</Link>
        {session.user.role === 'admin' && <Link href="/admin" aria-current={path.startsWith('/admin') ? 'page' : undefined} onClick={() => setOpen(false)}>Admin</Link>}
        <span className="nav-person">Hello, {session.user.name.split(' ')[0]}</span>
        <button className="text-button" disabled={signingOut} onClick={() => { setOpen(false); void signOut() }}>{signingOut ? 'Signing out…' : 'Sign out'}</button>
      </nav>
    </> : <div className="public-navigation"><span className="edition-label">Time well spent</span><Link href="/login">Sign in</Link></div>}
  </header>
}
