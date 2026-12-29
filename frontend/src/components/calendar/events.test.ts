import { describe, expect, it } from 'vitest'
import type { Week } from '../../types'
import { eventsOn } from './events'

const week: Week = {
  week_start: '2027-06-14T00:00:00', week_end: '2027-06-20T23:59:59', children_present: [], notes: null,
  has_html_page: false, html_page_updated_at: null,
  weekday_events: [{ title: 'Dentist', day: 'tuesday', time: '3pm' }],
  weekend_plans: [{ title: 'Zoo', day: 'saturday' }],
  sports: [{ child_name: 'A', sport: 'Soccer', day: 'Tuesday', time: '5', location: 'Park' }],
  camps: [{ child_name: 'A', camp_name: 'Art', status: 'booked' }, { child_name: 'B', camp_name: 'Sail', status: 'waitlist' }],
  meals: [{ date: '2027-06-15', title: 'Tacos', recipe_id: null }],
}

describe('eventsOn', () => {
  it('gathers plans, sports, confirmed camps and dinner', () => {
    expect(eventsOn(week, 1).map(e => e.title)).toEqual(['Dentist', 'A: Soccer', 'A: Art', 'Tacos'])
  })
  it('leaves camps off the weekend', () => {
    expect(eventsOn(week, 5).map(e => e.title)).toEqual(['Zoo'])
  })
})
