import { useState } from 'react'
import { useAuth } from '../../context/AuthContext'
import { useRouter } from '../../hooks/useRouter'
import { btnPrimary, inputCls } from '../layout/styles'
import AuthFrame from './AuthFrame'
import GoogleButton, { googleEnabled } from './GoogleButton'

export default function Login() {
  const { login } = useAuth()
  const { navigate } = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(email, password)
      navigate('/today', true)
    } catch {
      setError('Wrong email or password.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Rabid Flamingos" subtitle="Sign in to the family hub">
      <form onSubmit={handleSubmit} className="space-y-3">
        {error && <p role="alert" className="text-[var(--danger)] text-sm text-center">{error}</p>}
        <input type="email" aria-label="Email" placeholder="Email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} className={inputCls} required />
        <input type="password" aria-label="Password" placeholder="Password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} className={inputCls} required />
        <button type="submit" disabled={busy} className={`${btnPrimary} w-full`}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
      {googleEnabled && (
        <>
          <p className="text-center text-xs text-[var(--text-muted)]">or</p>
          <GoogleButton onError={setError} />
        </>
      )}
      <p className="text-center text-sm text-[var(--text-secondary)]">
        <a href="/forgot-password" onClick={e => { e.preventDefault(); navigate('/forgot-password') }} className="text-[var(--accent)]">Forgot password?</a>
      </p>
      <p className="text-center text-sm text-[var(--text-secondary)]">
        New here?{' '}
        <a href="/register" onClick={e => { e.preventDefault(); navigate('/register') }} className="text-[var(--accent)]">Create an account</a>
      </p>
    </AuthFrame>
  )
}
