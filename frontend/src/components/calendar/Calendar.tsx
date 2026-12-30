import { useState } from 'react'
import { useLoad } from '../../hooks/useLoad'
import { DAYS, addDays, dayName, iso, linkedWeek, mondayOf, parseDay, shortDate, today } from '../../lib/dates'
import type { Settings, Week } from '../../types'
import { btnSecondary, cardCls } from '../layout/styles'
import { ErrorText, PageTitle } from '../layout/ui'
import { TONE, eventsOn } from './events'
import WeekEditor from './WeekEditor'
import WeekPage from './WeekPage'

export default function Calendar() {
  const settings = useLoad<Settings>('/api/settings')
  if (!settings.data) return <><PageTitle title="Calendar" /><ErrorText message={settings.error} /></>
  return <CalendarView settings={settings.data} />
}

function CalendarView({ settings }: { settings: Settings }) {
  const [view, setView] = useState<'weeks' | 'month'>('weeks')
  const [from, setFrom] = useState(() => linkedWeek(window.location.hash) ?? mondayOf(today()))
  const [month, setMonth] = useState(() => today().slice(0, 7))
  const [editing, setEditing] = useState<Week | null>(null)
  const [page, setPage] = useState<string | null>(null)

  const first = view === 'weeks' ? from : mondayOf(`${month}-01`)
  const last = view === 'weeks' ? addDays(from, settings.default_months_out * 30) : addDays(first, 41)
  const { data: weeks, error, reload } = useLoad<Week[]>(`/api/weeks?start_date=${first}T00:00:00&end_date=${last}T00:00:00`)

  const kids = (ids: string[]) => settings.child_groups.filter(c => ids.includes(c.id))
  const shiftMonth = (n: number) => {
    const d = parseDay(`${month}-01`)
    d.setMonth(d.getMonth() + n)
    setMonth(iso(d).slice(0, 7))
  }

  return (
    <div className="space-y-4">
      <PageTitle title="Calendar">
        <div className="flex gap-2">
          <button className={btnSecondary} aria-pressed={view === 'weeks'} onClick={() => setView('weeks')}>Weeks</button>
          <button className={btnSecondary} aria-pressed={view === 'month'} onClick={() => setView('month')}>Month</button>
        </div>
      </PageTitle>
      <div className="flex items-center gap-2">
        <button className={btnSecondary} onClick={() => (view === 'weeks' ? setFrom(addDays(from, -28)) : shiftMonth(-1))}>← Earlier</button>
        <button className={btnSecondary} onClick={() => (view === 'weeks' ? setFrom(mondayOf(today())) : setMonth(today().slice(0, 7)))}>Today</button>
        <button className={btnSecondary} onClick={() => (view === 'weeks' ? setFrom(addDays(from, 28)) : shiftMonth(1))}>Later →</button>
      </div>
      <ErrorText message={error} />

      {view === 'month' && (
        <>
          <h2 className="text-xl font-semibold">{parseDay(`${month}-01`).toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}</h2>
          <div className="grid grid-cols-7 gap-1">
            {DAYS.map(d => <div key={d} className="text-xs font-bold text-center text-[var(--text-muted)]">{d.slice(0, 3)}</div>)}
            {weeks?.flatMap(week => DAYS.map((_, i) => {
              const date = addDays(week.week_start.slice(0, 10), i)
              const events = eventsOn(week, i)
              return (
                <button key={date} onClick={() => setEditing(week)} aria-label={`${shortDate(date)}, ${events.length} items`}
                  className={`${cardCls} !rounded-lg min-h-[76px] min-w-0 p-1 text-left align-top flex flex-col gap-0.5 ${date.startsWith(month) ? '' : 'opacity-50'} ${date === today() ? '!border-[var(--accent)] !border-2' : ''}`}>
                  <span className="text-xs font-bold">{Number(date.slice(8))}</span>
                  {events.slice(0, 3).map(e => <span key={e.key} className={`text-[11px] truncate rounded px-1 ${TONE[e.tone]}`}>{e.title}</span>)}
                  {events.length > 3 && <span className="text-[11px]">+{events.length - 3}</span>}
                </button>
              )
            }))}
          </div>
        </>
      )}

      {view === 'weeks' && (
        <div className="grid gap-3 md:grid-cols-2">
          {weeks?.map(week => {
            const start = week.week_start.slice(0, 10)
            const days = DAYS.map((_, i) => ({ date: addDays(start, i), events: eventsOn(week, i) })).filter(d => d.events.length)
            return (
              <article key={start} className={`${cardCls} p-4 space-y-3 ${start === mondayOf(today()) ? '!border-2 !border-[var(--accent)]' : ''}`}>
                <div className="flex items-center justify-between gap-2">
                  <h2 className="text-lg font-semibold">{shortDate(start)} – {shortDate(addDays(start, 6))}</h2>
                  <div className="flex gap-2">
                    {week.has_html_page && <button className={btnSecondary} onClick={() => setPage(start)}>View page</button>}
                    <button className={btnSecondary} onClick={() => setEditing(week)}>Edit</button>
                  </div>
                </div>
                {kids(week.children_present).length > 0 && (
                  <p className="text-sm text-[var(--text-secondary)]">Weekend: {kids(week.children_present).map(c => c.name).join(', ')}</p>
                )}
                {days.map(d => (
                  <div key={d.date} className="space-y-1">
                    <div className="text-xs font-bold text-[var(--text-muted)]">{dayName(d.date)} · {shortDate(d.date)}</div>
                    {d.events.map(e => (
                      <div key={e.key} className={`rounded-lg px-2.5 py-1.5 text-sm ${TONE[e.tone]}`}>
                        <span className="font-semibold">{e.title}</span>{e.sub && <span> · {e.sub}</span>}
                      </div>
                    ))}
                  </div>
                ))}
                {days.length === 0 && <p className="text-sm text-[var(--text-muted)]">Nothing planned.</p>}
                {week.notes && <p className="text-sm whitespace-pre-wrap text-[var(--text-secondary)]">{week.notes}</p>}
              </article>
            )
          })}
        </div>
      )}

      {editing && <WeekEditor week={editing} children_={settings.child_groups} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); void reload() }} />}
      {page && <WeekPage start={page} onClose={() => setPage(null)} />}
    </div>
  )
}
