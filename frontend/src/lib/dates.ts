// Dates travel as "YYYY-MM-DD" in the viewer's own calendar; never go through UTC.
export const DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'] as const

export function iso(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export function parseDay(value: string): Date {
  const [y, m, d] = value.slice(0, 10).split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function addDays(value: string, n: number): string {
  const d = parseDay(value)
  d.setDate(d.getDate() + n)
  return iso(d)
}

export function mondayOf(value: string): string {
  return addDays(value, -((parseDay(value).getDay() + 6) % 7))
}

export const today = () => iso(new Date())

export function shortDate(value: string): string {
  return parseDay(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

export function dayName(value: string): string {
  return parseDay(value).toLocaleDateString('en-US', { weekday: 'short' })
}

/** The week a link like /calendar#week-card-2027-06-14 points at (sent in agent alerts). */
export function linkedWeek(hash: string): string | null {
  const match = /^#week-card-(\d{4}-\d{2}-\d{2})$/.exec(hash)
  return match ? mondayOf(match[1]) : null
}

export const titleCase = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
