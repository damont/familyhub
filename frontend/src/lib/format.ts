/** "1 h 15 min" from minutes. Empty string when unknown. */
export function formatMinutes(minutes: number | null | undefined): string {
  if (!minutes || minutes <= 0) return ''
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h === 0) return `${m} min`
  return m === 0 ? `${h} h` : `${h} h ${m} min`
}

/** Group consecutive items by their `group` label, keeping order. */
export function groupBy<T extends { group?: string | null }>(items: T[]): { group: string | null; items: T[] }[] {
  const out: { group: string | null; items: T[] }[] = []
  for (const item of items) {
    const group = item.group ?? null
    const last = out[out.length - 1]
    if (last && last.group === group) last.items.push(item)
    else out.push({ group, items: [item] })
  }
  return out
}

/** One non-empty trimmed line per entry. */
export function splitLines(text: string): string[] {
  return text.split(/\r?\n/).map(l => l.trim()).filter(Boolean)
}

/** Comma separated words to a clean list. */
export function splitTags(text: string): string[] {
  return text.split(',').map(t => t.trim()).filter(Boolean)
}

export function parseMinutes(text: string): number | null {
  const n = parseInt(text, 10)
  return Number.isFinite(n) && n >= 0 ? n : null
}
