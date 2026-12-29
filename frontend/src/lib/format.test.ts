import { describe, expect, it } from 'vitest'
import { formatMinutes, groupBy, parseMinutes, splitLines, splitTags } from './format'

describe('format helpers', () => {
  it('formats minutes', () => {
    expect(formatMinutes(null)).toBe('')
    expect(formatMinutes(0)).toBe('')
    expect(formatMinutes(45)).toBe('45 min')
    expect(formatMinutes(60)).toBe('1 h')
    expect(formatMinutes(75)).toBe('1 h 15 min')
  })

  it('groups consecutive items by label, keeping order', () => {
    const grouped = groupBy([{ group: null, n: 1 }, { group: 'Sauce', n: 2 }, { group: 'Sauce', n: 3 }, { group: null, n: 4 }])
    expect(grouped.map(g => [g.group, g.items.length])).toEqual([[null, 1], ['Sauce', 2], [null, 1]])
  })

  it('splits lines and drops blanks', () => {
    expect(splitLines(' a \n\n b\r\n')).toEqual(['a', 'b'])
  })

  it('splits tags', () => {
    expect(splitTags('dinner, quick ,, ')).toEqual(['dinner', 'quick'])
  })

  it('parses minutes', () => {
    expect(parseMinutes('15')).toBe(15)
    expect(parseMinutes('')).toBeNull()
    expect(parseMinutes('abc')).toBeNull()
    expect(parseMinutes('-5')).toBeNull()
  })
})
