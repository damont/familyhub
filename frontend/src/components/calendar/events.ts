import type { Week } from '../../types'
import { DAYS, addDays } from '../../lib/dates'

export interface DayEvent { key: string; title: string; sub: string; tone: 'plan' | 'sport' | 'camp' | 'meal' }

export const TONE: Record<DayEvent['tone'], string> = {
  plan: 'bg-[var(--teal-bg)] text-[var(--teal)]',
  sport: 'bg-[var(--sun-bg)] text-[var(--sun)]',
  camp: 'bg-[var(--bg-raised)] text-[var(--text-primary)]',
  meal: 'bg-[var(--selected-bg)] text-[var(--accent)]',
}

/** Everything happening on one day of a week, in one list. */
export function eventsOn(week: Week, dayIndex: number): DayEvent[] {
  const day = DAYS[dayIndex]
  const date = addDays(week.week_start.slice(0, 10), dayIndex)
  const out: DayEvent[] = []
  for (const [i, p] of [...week.weekday_events, ...week.weekend_plans].entries()) {
    if (p.day === day) out.push({ key: `p${i}`, title: p.title, sub: p.time ?? '', tone: 'plan' })
  }
  week.sports.forEach((s, i) => {
    if (s.day.toLowerCase() === day) {
      out.push({ key: `s${i}`, title: `${s.child_name}: ${s.sport}`, sub: [s.time, s.location].filter(Boolean).join(' · '), tone: 'sport' })
    }
  })
  if (dayIndex < 5) {
    week.camps.filter(c => c.status !== 'waitlist').forEach((c, i) => {
      out.push({ key: `c${i}`, title: `${c.child_name}: ${c.camp_name}`, sub: '', tone: 'camp' })
    })
  }
  week.meals.filter(m => m.date === date).forEach(m => {
    out.push({ key: `m${m.date}`, title: m.title, sub: 'Dinner', tone: 'meal' })
  })
  return out
}
