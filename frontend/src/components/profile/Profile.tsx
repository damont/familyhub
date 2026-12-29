import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../context/AuthContext'
import { SKILL_APP_NAME, SKILL_COPY, agentSkill, downloadGuide } from '../../lib/agentSkill'
import { downloadAllSkills } from '../../lib/familySkills'
import { btnPrimary, btnSecondary, cardCls } from '../layout/styles'

const DURATIONS = [
  { days: 1, label: '1 day' },
  { days: 7, label: '7 days' },
  { days: 30, label: '30 days' },
  { days: 90, label: '90 days' },
  { days: 365, label: '1 year' },
]

export default function Profile() {
  const { user, logout } = useAuth()
  const [days, setDays] = useState(365)
  const [token, setToken] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const origin = window.location.origin

  const generate = async () => {
    setBusy(true)
    setError('')
    setCopied(false)
    try {
      const res = await api.post<{ access_token: string }>('/api/auth/agent-token', { expires_in_days: days })
      setToken(res.access_token)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create a token.')
    } finally {
      setBusy(false)
    }
  }

  const copy = async () => {
    if (!token) return
    try {
      await navigator.clipboard.writeText(token)
      setCopied(true)
    } catch {
      setError('Could not copy. Select the text and copy it by hand.')
    }
  }

  const downloadGuideFile = () =>
    downloadGuide(SKILL_APP_NAME, agentSkill({ appName: SKILL_APP_NAME, baseUrl: origin, ...SKILL_COPY }))

  return (
    <div className="space-y-5">

      <section className={`${cardCls} p-4 space-y-1`}>
        <p className="font-semibold">{user?.name}</p>
        <p className="text-sm text-[var(--text-secondary)]">{user?.email}</p>
        <button onClick={logout} className={`${btnSecondary} mt-2`}>Sign out</button>
      </section>

      <section className={`${cardCls} p-4 space-y-3`}>
        <h2 className="font-semibold">Connect an agent</h2>
        <p className="text-sm text-[var(--text-secondary)]">
          An agent can manage the calendar, recipes, meals, camps and trips for you. Give it the skills and a token.
        </p>

        <div className="flex flex-col sm:flex-row gap-2">
          <button onClick={() => downloadAllSkills(origin)} className={`${btnSecondary} flex-1`}>Download agent skills (.zip)</button>
          <button onClick={downloadGuideFile} className={`${btnSecondary} flex-1`}>Download setup guide (.md)</button>
        </div>

        <div className="flex gap-2 items-center">
          <label htmlFor="duration" className="text-sm text-[var(--text-secondary)]">Token lasts</label>
          <select id="duration" value={days} onChange={e => setDays(Number(e.target.value))} className="px-3 py-2 bg-[var(--bg-surface)] border border-[var(--border-color)] rounded-lg min-h-[44px]">
            {DURATIONS.map(d => <option key={d.days} value={d.days}>{d.label}</option>)}
          </select>
          <button onClick={generate} disabled={busy} className={`${btnPrimary} flex-1`}>{busy ? 'Creating…' : 'Generate token'}</button>
        </div>
        {error && <p role="alert" className="text-[var(--danger)] text-sm">{error}</p>}

        {token && (
          <div className="space-y-2">
            <p className="text-sm text-[var(--warning)]">Copy it now. It is shown once, and anyone with it can read and change your family's data.</p>
            <textarea readOnly aria-label="Agent token" value={token} rows={4} onFocus={e => e.currentTarget.select()} className="w-full px-3 py-2 bg-[var(--bg-main)] border border-[var(--border-color)] rounded-lg font-mono text-xs break-all" />
            <div className="flex gap-2">
              <button onClick={copy} className={`${btnPrimary} flex-1`}>{copied ? 'Copied ✓' : 'Copy to clipboard'}</button>
              <button onClick={() => { setToken(null); setCopied(false) }} className={btnSecondary}>Done</button>
            </div>
          </div>
        )}

        <div className="text-sm text-[var(--text-secondary)] space-y-1 pt-2 border-t border-[var(--border-color)]">
          <p>For agents and scripts:</p>
          <ul className="list-disc pl-5">
            <li><a className="text-[var(--accent)]" href="/api/agent" target="_blank" rel="noopener noreferrer">API docs</a></li>
            <li><a className="text-[var(--accent)]" href="/api/openapi.json" target="_blank" rel="noopener noreferrer">OpenAPI schema</a></li>
          </ul>
        </div>
      </section>
    </div>
  )
}
