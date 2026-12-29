import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import { useLoad } from '../../hooks/useLoad'
import type { ChildGroup, FamilyInfo, Settings } from '../../types'
import { btnPrimary, btnSecondary, inputCls } from '../layout/styles'
import { ErrorText, Field, Panel } from '../layout/ui'

export default function Family() {
  const family = useLoad<FamilyInfo>('/api/family')
  const settings = useLoad<Settings>('/api/settings')
  const [children, setChildren] = useState<ChildGroup[]>([])
  const [months, setMonths] = useState(3)
  const [code, setCode] = useState('')
  const [join, setJoin] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (settings.data) {
      setChildren(settings.data.child_groups)
      setMonths(settings.data.default_months_out)
    }
  }, [settings.data])

  const change = (i: number, c: Partial<ChildGroup>) => { setSaved(false); setChildren(children.map((x, j) => (j === i ? { ...x, ...c } : x))) }

  const save = (e: React.FormEvent) => {
    e.preventDefault()
    const child_groups = children.filter(c => c.name.trim()).map(c => ({ ...c, abbreviation: c.abbreviation || c.name.slice(0, 1).toUpperCase() }))
    void settings.act(() => api.put('/api/settings', { child_groups, default_months_out: months })).then(setSaved)
  }

  return (
    <>
      <ErrorText message={family.error || settings.error} />
      <Panel title={family.data?.name ?? 'Family'}>
        {family.data?.members.map(m => <p key={m.id}>{m.name} <span className="text-sm text-[var(--text-muted)]">{m.email}</span></p>)}
        <button className={btnSecondary} onClick={() => api.post<{ code: string }>('/api/family/invite').then(r => setCode(r.code))}>Invite someone</button>
        {code && <p role="status" className="text-sm">Have them sign in, open Family and enter <code className="font-bold select-all">{code}</code>. Works once, for 7 days.</p>}
        <form className="flex gap-2" onSubmit={e => {
          e.preventDefault()
          if (window.confirm("Join that family? You'll see their calendar and recipes instead of yours.")) {
            void family.act(() => api.post('/api/family/join', { code: join })).then(ok => { if (ok) { setJoin(''); void settings.reload() } })
          }
        }}>
          <input aria-label="Invite code" placeholder="Have an invite code?" value={join} onChange={e => setJoin(e.target.value)} className={inputCls} required />
          <button className={btnSecondary}>Join</button>
        </form>
      </Panel>
      <Panel title="Kids and calendar">
        <form onSubmit={save} className="space-y-3">
          {children.map((c, i) => (
            <div key={i} className="flex gap-2">
              <input aria-label="Child's name" placeholder="Name" value={c.name} onChange={e => change(i, { name: e.target.value })} className={inputCls} />
              <input aria-label="Short label" placeholder="Initial" maxLength={3} value={c.abbreviation} onChange={e => change(i, { abbreviation: e.target.value })} className={`${inputCls} !w-20 shrink-0`} />
              <button type="button" aria-label={`Remove ${c.name}`} className="min-w-[44px] text-[var(--danger)]" onClick={() => setChildren(children.filter((_, j) => j !== i))}>×</button>
            </div>
          ))}
          <button type="button" className={btnSecondary} onClick={() => setChildren([...children, { id: `child-${Date.now()}`, name: '', abbreviation: '', color: 'pink' }])}>Add a child</button>
          <Field label="Months of calendar to show">
            <input type="number" min={1} max={24} value={months} onChange={e => setMonths(Number(e.target.value))} className={inputCls} />
          </Field>
          <button type="submit" className={btnPrimary} disabled={!settings.data}>Save</button>
          {saved && <span role="status" className="ml-3 text-sm text-[var(--teal)]">Saved</span>}
        </form>
      </Panel>
    </>
  )
}
