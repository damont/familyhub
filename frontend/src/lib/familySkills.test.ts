import { strFromU8, unzipSync } from 'fflate'
import { describe, expect, it } from 'vitest'
import { allSkillsZip } from './familySkills'

describe('family hub skills', () => {
  it('zips every skill with the base URL and no token', () => {
    const files = unzipSync(allSkillsZip('https://hub.example.com/'))
    expect(Object.keys(files).sort()).toEqual([
      'david-calendar-email/SKILL.md', 'david-calendar-html/SKILL.md', 'david-calendar/SKILL.md',
      'family-planning/SKILL.md', 'recipes/SKILL.md',
    ])
    for (const file of Object.values(files)) {
      const md = strFromU8(file)
      expect(md).toContain('https://hub.example.com')
      expect(md).not.toMatch(/eyJ[A-Za-z0-9_-]{10,}/)
    }
  })
})
