import { useState } from 'react'
import { api } from '../../api/client'
import { useRouter } from '../../hooks/useRouter'
import { btnPrimary, inputCls } from '../layout/styles'
import AuthFrame from './AuthFrame'

export default function ForgotPassword() {
  const { navigate } = useRouter()
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await api.post('/api/auth/forgot-password', { email })
      setSent(true)
    } catch {
      setError('Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Reset password">
      {sent ? (
        <p className="text-center text-sm text-[var(--text-secondary)]">
          If that email is registered, a reset link is on its way.
        </p>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && <p role="alert" className="text-[var(--danger)] text-sm text-center">{error}</p>}
          <input type="email" aria-label="Email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} className={inputCls} required />
          <button type="submit" disabled={busy} className={`${btnPrimary} w-full`}>{busy ? 'Sending…' : 'Send reset link'}</button>
        </form>
      )}
      <p className="text-center text-sm">
        <a href="/login" onClick={e => { e.preventDefault(); navigate('/login') }} className="text-[var(--accent)]">Back to sign in</a>
      </p>
    </AuthFrame>
  )
}
