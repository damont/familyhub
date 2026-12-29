import { useState } from 'react'
import { api } from '../../api/client'
import { useRouter } from '../../hooks/useRouter'
import { btnPrimary, inputCls } from '../layout/styles'
import AuthFrame from './AuthFrame'

interface Props {
  token: string
}

export default function ResetPassword({ token }: Props) {
  const { navigate } = useRouter()
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await api.post('/api/auth/reset-password', { token, new_password: password })
      setDone(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'That link is not valid any more.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Choose a new password">
      {done ? (
        <p className="text-center text-sm text-[var(--text-secondary)]">Password changed. You can sign in now.</p>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && <p role="alert" className="text-[var(--danger)] text-sm text-center">{error}</p>}
          <input type="password" aria-label="New password" placeholder="New password (8+ characters)" autoComplete="new-password" minLength={8} value={password} onChange={e => setPassword(e.target.value)} className={inputCls} required />
          <button type="submit" disabled={busy} className={`${btnPrimary} w-full`}>{busy ? 'Saving…' : 'Change password'}</button>
        </form>
      )}
      <p className="text-center text-sm">
        <a href="/login" onClick={e => { e.preventDefault(); navigate('/login') }} className="text-[var(--accent)]">Go to sign in</a>
      </p>
    </AuthFrame>
  )
}
