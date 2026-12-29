import { useLoad } from '../../hooks/useLoad'
import { parseDay, shortDate, today } from '../../lib/dates'
import type { Today } from '../../types'
import { btnSecondary } from '../layout/styles'
import { ErrorText, PageTitle, Panel } from '../layout/ui'

export default function TodayPage({ navigate }: { navigate: (to: string) => void }) {
  const { data, error } = useLoad<Today>(`/api/today?day=${today()}`)
  const heading = parseDay(today()).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })
  const go = (to: string, label: string) => (
    <a href={to} onClick={e => { e.preventDefault(); navigate(to) }} className={btnSecondary}>{label}</a>
  )
  return (
    <div className="space-y-4">
      <PageTitle title={heading} />
      <ErrorText message={error} />
      {data && (
        <div className="grid gap-4 md:grid-cols-2">
          <Panel title="Today">
            {data.events.length === 0 && <p className="text-[var(--text-muted)]">Nothing on the calendar.</p>}
            {data.events.map((e, i) => (
              <div key={i} className="rounded-xl bg-[var(--teal-bg)] px-3 py-2">
                <p className="font-bold">{e.title}</p>
                <p className="text-sm text-[var(--text-secondary)]">{[e.time, e.detail].filter(Boolean).join(' · ')}</p>
              </div>
            ))}
            {go('/calendar', 'Open calendar')}
          </Panel>
          <Panel title="Dinner">
            <p className={data.dinner ? 'text-lg font-semibold' : 'text-[var(--text-muted)]'}>{data.dinner?.title ?? 'Not planned yet.'}</p>
            <div className="flex gap-2">
              {data.dinner?.recipe_id && go(`/recipes/${data.dinner.recipe_id}`, 'Open recipe')}
              {go('/meals', 'Plan meals')}
            </div>
          </Panel>
          <Panel title="Summer camp">
            <p>{data.camp_gaps > 0 ? `${data.camp_gaps} open ${data.camp_gaps === 1 ? 'week' : 'weeks'} to fill` : 'No gaps.'}</p>
            {data.deadlines.map(d => (
              <p key={`${d.camp_id}${d.kind}`} className="rounded-xl bg-[var(--sun-bg)] px-3 py-2 text-sm">
                <strong>{shortDate(d.date)}</strong> · {d.camp_name} {d.kind === 'deposit' ? 'deposit due' : 'registration opens'}
              </p>
            ))}
            {go('/camps', 'Open camps')}
          </Panel>
          <Panel title="Next trip">
            <p className={data.next_trip ? 'text-lg font-semibold' : 'text-[var(--text-muted)]'}>{data.next_trip?.name ?? 'Nothing planned.'}</p>
            {data.next_trip?.start_date && <p className="text-sm">{shortDate(data.next_trip.start_date)}</p>}
            {go('/trips', 'Open trips')}
          </Panel>
        </div>
      )}
    </div>
  )
}
