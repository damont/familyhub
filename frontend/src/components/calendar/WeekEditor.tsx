import { useState } from 'react'
import { api } from '../../api/client'
import { DAYS, addDays, shortDate, titleCase } from '../../lib/dates'
import type { ChildGroup, SportsEvent, Week, WeekendPlan } from '../../types'
import { btnPrimary, btnSecondary, inputCls } from '../layout/styles'
import { Dialog, ErrorText } from '../layout/ui'

interface Props { week: Week; children_: ChildGroup[]; onClose: () => void; onSaved: () => void }

export default function WeekEditor({ week, children_, onClose, onSaved }: Props) {
  const start = week.week_start.slice(0, 10)
  const [present, setPresent] = useState(week.children_present)
  const [plans, setPlans] = useState<WeekendPlan[]>([...week.weekday_events, ...week.weekend_plans])
  const [sports, setSports] = useState<SportsEvent[]>(week.sports)
  const [notes, setNotes] = useState(week.notes ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const dayOptions = DAYS.map((d, i) => <option key={d} value={d}>{titleCase(d).slice(0, 3)} · {shortDate(addDays(start, i))}</option>)
  const weekend = (day: string) => day === 'saturday' || day === 'sunday'
  const setPlan = (i: number, change: Partial<WeekendPlan>) => setPlans(plans.map((p, j) => (j === i ? { ...p, ...change } : p)))
  const setSport = (i: number, change: Partial<SportsEvent>) => setSports(sports.map((s, j) => (j === i ? { ...s, ...change } : s)))

  const save = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const named = plans.filter(p => p.title.trim())
      await api.put(`/api/weeks/${start}T00:00:00`, {
        children_present: present,
        weekday_events: named.filter(p => !weekend(p.day)),
        weekend_plans: named.filter(p => weekend(p.day)),
        sports: sports.filter(s => s.sport.trim()),
        notes: notes.trim() || null,
      })
      onSaved()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save.')
      setBusy(false)
    }
  }

  const remove = 'min-h-[44px] px-2 text-sm text-[var(--danger)]'

  return (
    <Dialog title={`Week of ${shortDate(start)}`} onClose={onClose}>
      <form onSubmit={save} className="space-y-5">
        <ErrorText message={error} />
        {children_.length > 0 && (
          <fieldset>
            <legend className="font-semibold mb-1">Kids here this weekend</legend>
            <div className="flex flex-wrap gap-4">
              {children_.map(c => (
                <label key={c.id} className="flex items-center gap-2 min-h-[44px]">
                  <input type="checkbox" className="w-5 h-5 accent-[var(--accent)]" checked={present.includes(c.id)}
                    onChange={e => setPresent(e.target.checked ? [...present, c.id] : present.filter(id => id !== c.id))} />
                  {c.name}
                </label>
              ))}
            </div>
          </fieldset>
        )}

        <fieldset className="space-y-2">
          <legend className="font-semibold mb-1">Plans and events</legend>
          {plans.map((p, i) => (
            <div key={i} className="grid grid-cols-2 gap-2 border-t border-[var(--border-color)] pt-2">
              <input aria-label="Title" placeholder="What" value={p.title} onChange={e => setPlan(i, { title: e.target.value })} className={`${inputCls} col-span-2`} />
              <select aria-label="Day" value={p.day} onChange={e => setPlan(i, { day: e.target.value })} className={inputCls}>{dayOptions}</select>
              <input aria-label="Time" placeholder="Time" value={p.time ?? ''} onChange={e => setPlan(i, { time: e.target.value })} className={inputCls} />
              <button type="button" className={`${remove} justify-self-start`} onClick={() => setPlans(plans.filter((_, j) => j !== i))}>Remove</button>
            </div>
          ))}
          <button type="button" className={btnSecondary} onClick={() => setPlans([...plans, { title: '', day: 'saturday', time: '' }])}>Add plan</button>
        </fieldset>

        <fieldset className="space-y-2">
          <legend className="font-semibold mb-1">Sports</legend>
          {sports.map((s, i) => (
            <div key={i} className="grid grid-cols-2 gap-2 border-t border-[var(--border-color)] pt-2">
              <input aria-label="Child" placeholder="Child" value={s.child_name} onChange={e => setSport(i, { child_name: e.target.value })} className={inputCls} />
              <input aria-label="Sport" placeholder="Sport" value={s.sport} onChange={e => setSport(i, { sport: e.target.value })} className={inputCls} />
              <select aria-label="Sport day" value={s.day.toLowerCase()} onChange={e => setSport(i, { day: e.target.value })} className={inputCls}>{dayOptions}</select>
              <input aria-label="Sport time" placeholder="Time" value={s.time} onChange={e => setSport(i, { time: e.target.value })} className={inputCls} />
              <input aria-label="Location" placeholder="Location" value={s.location} onChange={e => setSport(i, { location: e.target.value })} className={`${inputCls} col-span-2`} />
              <button type="button" className={`${remove} justify-self-start`} onClick={() => setSports(sports.filter((_, j) => j !== i))}>Remove</button>
            </div>
          ))}
          <button type="button" className={btnSecondary} onClick={() => setSports([...sports, { child_name: '', sport: '', day: 'saturday', time: '', location: '' }])}>Add sport</button>
        </fieldset>

        <label className="block font-semibold">
          Notes
          <textarea value={notes} onChange={e => setNotes(e.target.value)} rows={4} className={`${inputCls} mt-1 font-normal`} />
        </label>

        <div className="flex gap-2">
          <button type="submit" disabled={busy} className={`${btnPrimary} flex-1`}>{busy ? 'Saving…' : 'Save'}</button>
          <button type="button" onClick={onClose} className={btnSecondary}>Cancel</button>
        </div>
      </form>
    </Dialog>
  )
}
