import { describe, expect, it } from 'vitest'
import { addDays, mondayOf, shortDate } from './dates'

describe('dates', () => {
  it('finds the Monday, including from a Sunday', () => {
    expect(mondayOf('2027-01-10')).toBe('2027-01-04')
    expect(mondayOf('2027-01-04')).toBe('2027-01-04')
  })
  it('crosses months and clock changes without slipping a day', () => {
    expect(addDays('2027-03-13', 2)).toBe('2027-03-15')
    expect(shortDate('2027-02-01T00:00:00')).toBe('Feb 1')
  })
})
