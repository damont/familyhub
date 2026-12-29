import { useState } from 'react'
import { useAuth } from '../../context/AuthContext'
import { useRouter } from '../../hooks/useRouter'
import { btnPrimary, inputCls } from '../layout/styles'
import AuthFrame from './AuthFrame'
import GoogleButton, { googleEnabled } from './GoogleButton'

export default function Register() {
  const { register } = useAuth()
  const { navigate } = useRouter()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await register(name, email, password)
      navigate('/today', true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create the account.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Create account" subtitle="Join or start your family hub">
      <form onSubmit={handleSubmit} className="space-y-3">
        {error && <p role="alert" className="text-[var(--danger)] text-sm text-center">{error}</p>}
        <input aria-label="Name" placeholder="Name" autoComplete="name" value={name} onChange={e => setName(e.target.value)} className={inputCls} required />
        <input type="email" aria-label="Email" placeholder="Email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} className={inputCls} required />
        <input type="password" aria-label="Password" placeholder="Password (8+ characters)" autoComplete="new-password" minLength={8} value={password} onChange={e => setPassword(e.target.value)} className={inputCls} required />
        <button type="submit" disabled={busy} className={`${btnPrimary} w-full`}>{busy ? 'Creating…' : 'Create account'}</button>
      </form>
      {googleEnabled && (
        <>
          <p className="text-center text-xs text-[var(--text-muted)]">or</p>
          <GoogleButton onError={setError} />
        </>
      )}
      <p className="text-center text-sm text-[var(--text-secondary)]">
        Already have one?{' '}
        <a href="/login" onClick={e => { e.preventDefault(); navigate('/login') }} className="text-[var(--accent)]">Sign in</a>
      </p>
    </AuthFrame>
  )
}
