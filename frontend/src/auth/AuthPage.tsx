import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, request } from '../api'
import { Artwork } from '../components/Artwork'
import { Field } from '../components/Field'
import { Link } from '../components/Link'
import { Notice } from '../components/Notice'
import { navigate, safeDestination } from '../navigation'
import { useAuth } from './context'
import { decodeUser } from './types'

export function AuthPage({ register, next }: { register: boolean; next: string | null }) {
  const { signIn, notice } = useAuth()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [pending, setPending] = useState(false)
  const [created, setCreated] = useState(false)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [issue, setIssue] = useState<ApiError | null>(null)
  const locked = useRef(false), active = useRef(true)
  useEffect(() => { active.current = true; return () => { active.current = false } }, [])
  useEffect(() => {
    const first = Object.keys(errors)[0]
    if (first) document.getElementById(first)?.focus()
  }, [errors])

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (locked.current) return
    const invalid: Record<string, string> = {}
    if (register && (!name.trim() || [...name.trim()].length > 100)) invalid.name = 'Enter your name (up to 100 characters).'
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()) || email.trim().length > 254) invalid.email = 'Enter a valid email address.'
    const length = [...password].length
    if (register ? length < 8 || length > 128 : !length || length > 128) invalid.password = register ? 'Use 8–128 characters.' : 'Enter your password (up to 128 characters).'
    setErrors(invalid); setIssue(null)
    if (Object.keys(invalid).length) return
    locked.current = true; setPending(true)
    try {
      if (register) {
        await request('/api/auth/register', decodeUser, { method: 'POST', body: { name: name.trim(), email: email.trim(), password } })
        if (active.current) { setCreated(true); setPassword('') }
      } else {
        await signIn(email.trim(), password)
        if (active.current) navigate(safeDestination(next), true)
      }
    } catch (error) {
      if (!active.current) return
      const failure = error instanceof ApiError ? error : new ApiError(0, 'NETWORK_ERROR', 'We could not complete this request. Please try again.')
      setIssue(failure)
      setErrors(Object.fromEntries(failure.fields.filter(field => ['name', 'email', 'password'].includes(field.field)).map(field => [field.field, field.message])))
    } finally { locked.current = false; if (active.current) setPending(false) }
  }

  if (created) return <section className="auth-success">
    <p className="eyebrow">A good beginning</p><h1>You're on the list.</h1>
    <p>Your account is ready. Sign in to find your next evening out.</p>
    <Link className="button" href="/login">Continue to sign in</Link>
  </section>
  return <div className="auth-layout">
    <section className="auth-story">
      <p className="eyebrow">A little anticipation</p>
      <h1>Find your next<br className="desktop-break" /> evening out.</h1>
      <p className="lede">Live sounds. New perspectives.<br />Good company, close to home.</p>
      <Artwork /><p className="story-caption">A considered guide to time well spent.</p>
    </section>
    <section className="auth-panel" aria-labelledby="auth-title">
      <p className="eyebrow">{register ? 'Start a new chapter' : 'Good to see you'}</p>
      <h2 id="auth-title">{register ? 'Make a little room for more.' : 'Welcome back.'}</h2>
      <p className="muted">{register ? 'A few details. A world of good plans.' : 'Sign in to discover the programme and keep your tickets together.'}</p>
      {notice && <Notice>{notice}</Notice>}
      {issue && <Notice focus={!Object.keys(errors).length}>{issue.message}</Notice>}
      <form onSubmit={submit} noValidate>
        <fieldset disabled={pending}>
          {register && <Field id="name" label="Your name" autoComplete="name" value={name} onChange={e => setName(e.target.value)} error={errors.name} />}
          <Field id="email" label="Email address" type="email" autoComplete="email" inputMode="email" value={email} onChange={e => setEmail(e.target.value)} error={errors.email} />
          <div className="password-field">
            <Field id="password" label="Password" type={visible ? 'text' : 'password'} autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} error={errors.password} hint={register ? '8–128 characters. Longer passphrases are welcome.' : undefined} />
            <button className="text-button password-toggle" type="button" aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? 'Hide password' : 'Show password'}</button>
          </div>
          <button className="button w-full" type="submit" disabled={pending}>{pending ? (register ? 'Creating account…' : 'Signing in…') : (register ? 'Create account' : 'Sign in')}</button>
        </fieldset>
      </form>
      <p className="auth-switch">{register ? 'Already have an account?' : 'New around here?'} <Link href={register ? '/login' : '/register'}>{register ? 'Sign in' : 'Create an account'}</Link></p>
      <p className="fine-print">Your secure browser session lasts up to 30 minutes, including page refreshes. Sign out when using a shared device.</p>
    </section>
  </div>
}
