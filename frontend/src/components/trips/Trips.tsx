import { useState } from 'react'
import { api } from '../../api/client'
import { useLoad } from '../../hooks/useLoad'
import { shortDate } from '../../lib/dates'
import type { Trip, TripItemKind } from '../../types'
import { btnDanger, btnPrimary, btnSecondary, inputCls } from '../layout/styles'
import { Dialog, ErrorText, Field, PageTitle, Panel } from '../layout/ui'

const KINDS: { kind: TripItemKind; title: string; add: string }[] = [
  { kind: 'booking', title: 'Bookings', add: 'Flights, hotel, car…' },
  { kind: 'idea', title: 'Ideas', add: 'Something to do or eat' },
  { kind: 'todo', title: 'To do', add: 'Passports, pet sitter…' },
  { kind: 'packing', title: 'Packing', add: 'Swimsuits, chargers…' },
]

export default function Trips() {
  const trips = useLoad<Trip[]>('/api/trips')
  const [chosen, setChosen] = useState<string | null>(null)
  const [editing, setEditing] = useState<Trip | 'new' | null>(null)
  const trip = trips.data?.find(t => t.id === chosen) ?? trips.data?.[0]

  return (
    <div className="space-y-4">
      <PageTitle title="Trips">
        <button className={btnPrimary} onClick={() => setEditing('new')}>New trip</button>
      </PageTitle>
      <ErrorText message={trips.error} />
      {trips.data?.length === 0 && <p className="text-[var(--text-muted)]">No trips yet.</p>}
      <div className="flex flex-wrap gap-2">
        {trips.data?.map(t => (
          <button key={t.id} aria-pressed={t.id === trip?.id} onClick={() => setChosen(t.id)} className={t.id === trip?.id ? btnPrimary : btnSecondary}>{t.name}</button>
        ))}
      </div>
      {trip && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-semibold">
              {[trip.start_date && shortDate(trip.start_date) + (trip.end_date ? ` – ${shortDate(trip.end_date)}` : ''), trip.travelers,
                trip.budget != null ? `$${trip.spent.toLocaleString()} of $${trip.budget.toLocaleString()}` : trip.spent ? `$${trip.spent.toLocaleString()} booked` : ''].filter(Boolean).join(' · ')}
            </p>
            <button className={btnSecondary} onClick={() => setEditing(trip)}>Edit trip</button>
          </div>
          {trip.notes && <p className="whitespace-pre-wrap text-[var(--text-secondary)]">{trip.notes}</p>}
          <div className="grid gap-4 md:grid-cols-2 items-start">
            {KINDS.map(k => <ItemList key={`${trip.id}${k.kind}`} trip={trip} {...k} act={trips.act} />)}
          </div>
        </>
      )}
      {editing && <TripDialog trip={editing === 'new' ? null : editing} onClose={() => setEditing(null)} onDone={id => { setEditing(null); if (id) setChosen(id); void trips.reload() }} />}
    </div>
  )
}

function ItemList({ trip, kind, title, add, act }: { trip: Trip; kind: TripItemKind; title: string; add: string; act: (change: () => Promise<unknown>) => Promise<boolean> }) {
  const [text, setText] = useState('')
  const [cost, setCost] = useState('')
  const base = `/api/trips/${trip.id}/items`
  return (
    <Panel title={title}>
      {trip.items.filter(i => i.kind === kind).map(item => (
        <div key={item.id} className="flex items-center gap-3 border-t border-[var(--border-color)] pt-2">
          <label className="flex flex-1 min-w-0 items-center gap-3 min-h-[44px]">
            <input type="checkbox" className="w-5 h-5 shrink-0 accent-[var(--accent)]" checked={item.done} onChange={e => act(() => api.put(`${base}/${item.id}`, { done: e.target.checked }))} />
            <span className="min-w-0 break-words">{item.title}{item.cost != null && ` · $${item.cost}`}{item.detail && <span className="block text-sm text-[var(--text-secondary)]">{item.detail}</span>}</span>
          </label>
          <button aria-label={`Remove ${item.title}`} className="min-w-[44px] min-h-[44px] text-[var(--danger)]" onClick={() => act(() => api.delete(`${base}/${item.id}`))}>×</button>
        </div>
      ))}
      <form className="flex gap-2" onSubmit={e => {
        e.preventDefault()
        if (!text.trim()) return
        void act(() => api.post(base, { kind, title: text.trim(), cost: cost ? Number(cost) : null })).then(ok => { if (ok) { setText(''); setCost('') } })
      }}>
        <input aria-label={`New ${title} item`} placeholder={add} value={text} onChange={e => setText(e.target.value)} className={inputCls} />
        {kind === 'booking' && <input aria-label="Cost" type="number" min="0" step="any" placeholder="$" value={cost} onChange={e => setCost(e.target.value)} className={`${inputCls} !w-24 shrink-0`} />}
        <button className={btnSecondary}>Add</button>
      </form>
    </Panel>
  )
}

function TripDialog({ trip, onClose, onDone }: { trip: Trip | null; onClose: () => void; onDone: (id?: string) => void }) {
  const [form, setForm] = useState({
    name: trip?.name ?? '', start_date: trip?.start_date ?? '', end_date: trip?.end_date ?? '',
    travelers: trip?.travelers ?? '', budget: trip?.budget?.toString() ?? '', notes: trip?.notes ?? '',
  })
  const [error, setError] = useState('')
  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setForm({ ...form, [key]: e.target.value })
  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    const body = { ...Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v || null])), budget: form.budget ? Number(form.budget) : null }
    try {
      const saved = trip ? await api.put<Trip>(`/api/trips/${trip.id}`, body) : await api.post<Trip>('/api/trips', body)
      onDone(saved.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save.')
    }
  }
  return (
    <Dialog title={trip ? 'Edit trip' : 'New trip'} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <ErrorText message={error} />
        <Field label="Name"><input required value={form.name} onChange={set('name')} className={inputCls} /></Field>
        <div className="grid grid-cols-2 gap-2">
          <Field label="Starts"><input type="date" value={form.start_date} onChange={set('start_date')} className={inputCls} /></Field>
          <Field label="Ends"><input type="date" value={form.end_date} onChange={set('end_date')} className={inputCls} /></Field>
        </div>
        <Field label="Who's going"><input value={form.travelers} onChange={set('travelers')} className={inputCls} /></Field>
        <Field label="Budget ($)"><input type="number" min="0" step="any" value={form.budget} onChange={set('budget')} className={inputCls} /></Field>
        <Field label="Notes"><textarea rows={3} value={form.notes} onChange={set('notes')} className={inputCls} /></Field>
        <div className="flex gap-2">
          <button type="submit" className={`${btnPrimary} flex-1`}>Save</button>
          {trip && <button type="button" className={btnDanger} onClick={() => window.confirm(`Delete ${trip.name}?`) && api.delete(`/api/trips/${trip.id}`).then(() => onDone()).catch(e => setError(e.message))}>Delete</button>}
        </div>
      </form>
    </Dialog>
  )
}
