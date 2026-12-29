import { useState } from 'react'
import { api } from '../../api/client'
import { useLoad } from '../../hooks/useLoad'
import { addDays, dayName, mondayOf, shortDate, today } from '../../lib/dates'
import type { Meal, RecipeList, ShoppingItem } from '../../types'
import { btnPrimary, btnSecondary, inputCls } from '../layout/styles'
import { Dialog, ErrorText, Field, PageTitle, Panel } from '../layout/ui'

export default function Meals({ navigate }: { navigate: (to: string) => void }) {
  const [start, setStart] = useState(() => mondayOf(today()))
  const end = addDays(start, 6)
  const meals = useLoad<Meal[]>(`/api/meals?start=${start}&end=${end}`)
  const list = useLoad<ShoppingItem[]>('/api/meals/shopping')
  const [picking, setPicking] = useState<string | null>(null)
  const [text, setText] = useState('')

  return (
    <div className="space-y-4">
      <PageTitle title="Meals">
        <div className="flex gap-2">
          <button className={btnSecondary} onClick={() => setStart(addDays(start, -7))} aria-label="Previous week">←</button>
          <button className={btnSecondary} onClick={() => setStart(mondayOf(today()))}>This week</button>
          <button className={btnSecondary} onClick={() => setStart(addDays(start, 7))} aria-label="Next week">→</button>
        </div>
      </PageTitle>
      <ErrorText message={meals.error || list.error} />
      <div className="grid gap-4 md:grid-cols-[2fr_1fr] items-start">
        <Panel title={`Dinners, week of ${shortDate(start)}`}>
          {Array.from({ length: 7 }, (_, i) => addDays(start, i)).map(date => {
            const meal = meals.data?.find(m => m.date === date)
            return (
              <div key={date} className="flex items-center gap-3 border-t border-[var(--border-color)] pt-2">
                <div className="w-14 shrink-0 font-display font-extrabold text-[var(--accent)]">{dayName(date)}</div>
                <div className="flex-1 min-w-0">
                  {meal?.recipe_id ? (
                    <a href={`/recipes/${meal.recipe_id}`} onClick={e => { e.preventDefault(); navigate(`/recipes/${meal.recipe_id}`) }} className="font-bold break-words">{meal.title}</a>
                  ) : (
                    <p className={meal ? 'font-bold break-words' : 'text-[var(--text-muted)]'}>{meal?.title ?? 'Nothing yet'}</p>
                  )}
                  {meal?.note && <p className="text-sm text-[var(--text-secondary)]">{meal.note}</p>}
                </div>
                <button className={btnSecondary} onClick={() => setPicking(date)}>{meal ? 'Change' : 'Pick'}</button>
              </div>
            )
          })}
          <button className={`${btnPrimary} w-full`} onClick={() => list.act(() => api.post('/api/meals/shopping/build', { start, end }))}>
            Add this week's ingredients to the list
          </button>
        </Panel>
        <Panel title="Shopping list">
          <form className="flex gap-2" onSubmit={e => {
            e.preventDefault()
            if (text.trim()) void list.act(() => api.post('/api/meals/shopping', { text })).then(ok => ok && setText(''))
          }}>
            <input aria-label="New item" placeholder="Add an item" value={text} onChange={e => setText(e.target.value)} className={inputCls} />
            <button className={btnSecondary}>Add</button>
          </form>
          {list.data?.map(item => (
            <label key={item.id} className="flex items-center gap-3 min-h-[44px]">
              <input type="checkbox" className="w-5 h-5 accent-[var(--accent)]" checked={item.checked}
                onChange={e => list.act(() => api.put(`/api/meals/shopping/${item.id}`, { checked: e.target.checked }))} />
              <span className={item.checked ? 'line-through text-[var(--text-muted)]' : ''}>{item.text}</span>
            </label>
          ))}
          {list.data?.some(i => i.checked) && (
            <button className={btnSecondary} onClick={() => list.act(() => api.delete('/api/meals/shopping/checked'))}>Clear ticked</button>
          )}
        </Panel>
      </div>
      {picking && <Picker date={picking} current={meals.data?.find(m => m.date === picking)} onClose={() => setPicking(null)} onDone={() => { setPicking(null); void meals.reload() }} />}
    </div>
  )
}

function Picker({ date, current, onClose, onDone }: { date: string; current?: Meal; onClose: () => void; onDone: () => void }) {
  const [q, setQ] = useState('')
  const [title, setTitle] = useState(current && !current.recipe_id ? current.title : '')
  const [error, setError] = useState('')
  const recipes = useLoad<RecipeList>(`/api/recipes?limit=20&sort=title&q=${encodeURIComponent(q)}`)
  const run = (change: () => Promise<unknown>) => change().then(onDone).catch(e => setError(e.message))
  return (
    <Dialog title={`Dinner · ${dayName(date)} ${shortDate(date)}`} onClose={onClose}>
      <div className="space-y-3">
        <ErrorText message={error || recipes.error} />
        <Field label="Pick a recipe"><input type="search" value={q} onChange={e => setQ(e.target.value)} className={inputCls} placeholder="Search recipes" /></Field>
        <ul className="max-h-56 overflow-y-auto divide-y divide-[var(--border-color)]">
          {recipes.data?.items.map(r => (
            <li key={r.id}><button className="w-full text-left min-h-[44px]" onClick={() => run(() => api.put(`/api/meals/${date}`, { recipe_id: r.id }))}>{r.title}</button></li>
          ))}
        </ul>
        <form className="flex gap-2" onSubmit={e => { e.preventDefault(); void run(() => api.put(`/api/meals/${date}`, { title })) }}>
          <input aria-label="Or type a meal" placeholder="Or type: leftovers, pizza out…" value={title} onChange={e => setTitle(e.target.value)} className={inputCls} required />
          <button className={btnPrimary}>Set</button>
        </form>
        {current && <button className={btnSecondary} onClick={() => run(() => api.delete(`/api/meals/${date}`))}>Clear this night</button>}
      </div>
    </Dialog>
  )
}
