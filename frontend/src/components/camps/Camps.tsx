import { useState } from 'react'
import { api } from '../../api/client'
import { useLoad } from '../../hooks/useLoad'
import { shortDate, today } from '../../lib/dates'
import type { Camp, CampPlan, CampSlot, CampStatus, ChildGroup } from '../../types'
import { btnDanger, btnPrimary, btnSecondary, cardCls, inputCls } from '../layout/styles'
import { Dialog, ErrorText, Field, PageTitle, Panel } from '../layout/ui'

const STATUS: Record<CampStatus, { label: string; cls: string }> = {
  idea: { label: 'Idea', cls: 'border-dashed border-[var(--text-muted)] bg-[var(--bg-surface)]' },
  waitlist: { label: 'Waitlist', cls: 'border-[var(--sun)] bg-[var(--sun-bg)]' },
  booked: { label: 'Booked', cls: 'border-[var(--teal)] bg-[var(--teal-bg)]' },
  paid: { label: 'Paid', cls: 'border-[var(--teal)] bg-[var(--teal-bg)]' },
  not_needed: { label: 'Not needed', cls: 'border-[var(--border-color)] bg-[var(--bg-raised)]' },
}

const summer = () => {
  const now = today()
  const year = Number(now.slice(0, 4)) + (Number(now.slice(5, 7)) > 8 ? 1 : 0)
  return { start: `${year}-06-14`, end: `${year}-08-27` }
}

export default function Camps({ navigate }: { navigate: (to: string) => void }) {
  const [range, setRange] = useState(summer)
  const plan = useLoad<CampPlan>(`/api/camps/plan?start=${range.start}&end=${range.end}`)
  const camps = useLoad<Camp[]>('/api/camps')
  const [slot, setSlot] = useState<{ child: ChildGroup; week: string; current?: CampSlot } | null>(null)
  const [camp, setCamp] = useState<Camp | 'new' | null>(null)
  const [gapsOnly, setGapsOnly] = useState(false)

  const data = plan.data
  const slotFor = (child: string, week: string) => data?.slots.find(s => s.child_id === child && s.week_start === week)
  const isGap = (child: string, week: string) => data?.gaps.some(g => g.child_id === child && g.week_start === week)
  const weeks = data?.weeks.filter(w => !gapsOnly || data.children.some(c => isGap(c.id, w))) ?? []
  const done = () => { setSlot(null); setCamp(null); void plan.reload(); void camps.reload() }

  return (
    <div className="space-y-4">
      <PageTitle title="Summer camp">
        <button className={btnPrimary} onClick={() => setCamp('new')}>Add a camp</button>
      </PageTitle>
      <ErrorText message={plan.error || camps.error} />

      <div className="flex flex-wrap items-end gap-3">
        <Field label="From"><input type="date" value={range.start} onChange={e => e.target.value && setRange({ ...range, start: e.target.value })} className={inputCls} /></Field>
        <Field label="To"><input type="date" value={range.end} onChange={e => e.target.value && setRange({ ...range, end: e.target.value })} className={inputCls} /></Field>
        <button className={btnSecondary} aria-pressed={gapsOnly} onClick={() => setGapsOnly(!gapsOnly)}>{gapsOnly ? 'Show all weeks' : 'Gaps only'}</button>
      </div>
      {data && <p className="font-semibold">{data.gaps.length} open · ${data.booked_cost.toLocaleString()} booked</p>}

      {data && data.children.length === 0 && (
        <Panel title="Add your kids first">
          <p>The grid has one column per child.</p>
          <button className={btnPrimary} onClick={() => navigate('/family')}>Open family settings</button>
        </Panel>
      )}

      {data && data.children.length > 0 && weeks.map(week => (
        <section key={week} className="space-y-1">
          <h2 className="text-base font-bold">Week of {shortDate(week)}</h2>
          <div className="grid gap-2 grid-cols-2 lg:grid-cols-[repeat(auto-fit,minmax(14rem,1fr))]">
            {data.children.map(child => {
              const s = slotFor(child.id, week)
              const style = s ? STATUS[s.status].cls : 'border-[var(--accent)] bg-[var(--selected-bg)]'
              return (
                <button key={child.id} onClick={() => setSlot({ child, week, current: s })} className={`text-left rounded-xl border-2 px-3 py-2 min-h-[64px] min-w-0 ${style}`}>
                  <span className="block text-xs font-bold">{child.name} · {s ? STATUS[s.status].label : 'Gap'}</span>
                  <span className="block text-sm font-semibold break-words">{s ? s.camp_name ?? s.note ?? '' : 'No plan yet'}</span>
                </button>
              )
            })}
          </div>
        </section>
      ))}

      <div className="grid gap-4 md:grid-cols-2">
        <Panel title="Camps we're looking at">
          {camps.data?.length === 0 && <p className="text-[var(--text-muted)]">None yet.</p>}
          {camps.data?.map(c => (
            <div key={c.id} className="border-t border-[var(--border-color)] pt-2 flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="font-bold break-words">{c.url ? <a href={c.url} target="_blank" rel="noopener noreferrer" className="text-[var(--accent)]">{c.name} ↗</a> : c.name}</p>
                <p className="text-sm text-[var(--text-secondary)]">{[c.ages, c.hours, c.location, c.cost_per_week != null ? `$${c.cost_per_week} a week` : ''].filter(Boolean).join(' · ')}</p>
              </div>
              <button className={btnSecondary} onClick={() => setCamp(c)}>Edit</button>
            </div>
          ))}
        </Panel>
        <Panel title="Coming dates">
          {data?.deadlines.length === 0 && <p className="text-[var(--text-muted)]">No registration or deposit dates yet.</p>}
          {data?.deadlines.map(d => (
            <p key={`${d.camp_id}${d.kind}`} className="rounded-xl bg-[var(--sun-bg)] px-3 py-2">
              <strong>{shortDate(d.date)}</strong> · {d.camp_name} {d.kind === 'deposit' ? `deposit due${d.amount ? ` ($${d.amount})` : ''}` : 'registration opens'}
            </p>
          ))}
        </Panel>
      </div>

      {slot && <SlotDialog {...slot} camps={camps.data ?? []} onClose={() => setSlot(null)} onDone={done} />}
      {camp && <CampDialog camp={camp === 'new' ? null : camp} onClose={() => setCamp(null)} onDone={done} />}
    </div>
  )
}

function SlotDialog({ child, week, current, camps, onClose, onDone }: {
  child: ChildGroup; week: string; current?: CampSlot; camps: Camp[]; onClose: () => void; onDone: () => void
}) {
  const [campId, setCampId] = useState(current?.camp_id ?? '')
  const [status, setStatus] = useState<CampStatus>(current?.status ?? 'idea')
  const [note, setNote] = useState(current?.note ?? '')
  const [error, setError] = useState('')
  const run = (change: () => Promise<unknown>) => change().then(onDone).catch(e => setError(e.message))
  return (
    <Dialog title={`${child.name} · week of ${shortDate(week)}`} onClose={onClose}>
      <form className="space-y-3" onSubmit={e => {
        e.preventDefault()
        void run(() => api.put('/api/camps/weeks', { child_id: child.id, week_start: week, camp_id: campId || null, status, note: note.trim() || null }))
      }}>
        <ErrorText message={error} />
        <Field label="Camp">
          <select value={campId} onChange={e => setCampId(e.target.value)} className={inputCls}>
            <option value="">No camp</option>
            {camps.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </Field>
        <Field label="Status">
          <select value={status} onChange={e => setStatus(e.target.value as CampStatus)} className={inputCls}>
            {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
          </select>
        </Field>
        <Field label="Note"><input value={note} onChange={e => setNote(e.target.value)} className={inputCls} placeholder="Grandparents, vacation…" /></Field>
        <div className="flex gap-2">
          <button type="submit" className={`${btnPrimary} flex-1`}>Save</button>
          {current && <button type="button" className={btnDanger} onClick={() => run(() => api.delete(`/api/camps/weeks/${child.id}/${week}`))}>Clear</button>}
        </div>
      </form>
    </Dialog>
  )
}

const FIELDS = [
  ['name', 'Name', 'text'], ['url', 'Web page', 'url'], ['location', 'Where', 'text'], ['ages', 'Ages', 'text'], ['hours', 'Hours', 'text'],
  ['cost_per_week', 'Cost per week ($)', 'number'], ['registration_opens', 'Registration opens', 'date'],
  ['deposit_due', 'Deposit due', 'date'], ['deposit_amount', 'Deposit ($)', 'number'], ['notes', 'Notes', 'text'],
] as const

function CampDialog({ camp, onClose, onDone }: { camp: Camp | null; onClose: () => void; onDone: () => void }) {
  const [form, setForm] = useState<Record<string, string>>(() => Object.fromEntries(FIELDS.map(([k]) => [k, String(camp?.[k] ?? '')])))
  const [error, setError] = useState('')
  const run = (change: () => Promise<unknown>) => change().then(onDone).catch(e => setError(e.message))
  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    const body = Object.fromEntries(FIELDS.map(([k, , type]) => [k, form[k] === '' ? null : type === 'number' ? Number(form[k]) : form[k]]))
    void run(() => (camp ? api.put(`/api/camps/${camp.id}`, body) : api.post('/api/camps', body)))
  }
  return (
    <Dialog title={camp ? 'Edit camp' : 'Add a camp'} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <ErrorText message={error} />
        {FIELDS.map(([key, label, type]) => (
          <Field key={key} label={label}>
            <input type={type} step={type === 'number' ? 'any' : undefined} min={type === 'number' ? 0 : undefined} required={key === 'name'}
              value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })} className={inputCls} />
          </Field>
        ))}
        <div className={`flex gap-2 ${cardCls} !border-0`}>
          <button type="submit" className={`${btnPrimary} flex-1`}>Save</button>
          {camp && (
            <button type="button" className={btnDanger} onClick={() => window.confirm(`Delete ${camp.name} and its weeks?`) && run(() => api.delete(`/api/camps/${camp.id}`))}>Delete</button>
          )}
        </div>
      </form>
    </Dialog>
  )
}
