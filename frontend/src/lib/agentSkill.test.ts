import { unzipSync, strFromU8 } from 'fflate'
import { describe, expect, it } from 'vitest'
import { agentSkill, recipesSkillMarkdown, recipesSkillZip } from './agentSkill'

const sample = {
  appName: 'demo',
  baseUrl: 'https://demo.example.com',
  description: 'demo is a placeholder.',
  dataModel: 'There is one Thing.',
  capabilities: ['do a thing'],
}

describe('agentSkill template', () => {
  it('uses <base> placeholders in discovery URLs', () => {
    const md = agentSkill(sample)
    expect(md).toContain('<base>/api/openapi.json')
    expect(md).toContain('<base>/api/agent')
  })

  it('strips a trailing slash from baseUrl', () => {
    expect(agentSkill({ ...sample, baseUrl: 'https://demo.example.com/' })).not.toContain('https://demo.example.com//')
  })

  it('does not list any specific endpoint path', () => {
    expect(agentSkill(sample)).not.toMatch(/\/api\/(recipes|imports|photos|auth)\b/)
  })

  it('does not embed any token-shaped value', () => {
    expect(agentSkill(sample)).not.toMatch(/eyJ[A-Za-z0-9_-]{10,}/)
  })

  it('tells the agent what to ask the operator for', () => {
    const md = agentSkill(sample)
    expect(md).toContain('What you need before you can call anything')
    expect(md).toMatch(/ask the operator/i)
    expect(md).toContain('Authorization: Bearer')
  })

  it('includes the failure-mode table', () => {
    const md = agentSkill(sample)
    for (const code of ['401', '403', '404', '409', '422', '5xx']) expect(md).toContain(`| ${code} |`)
  })
})

describe('recipes skill', () => {
  it('has the frontmatter an agent needs to install it', () => {
    const md = recipesSkillMarkdown('https://recipes.example.com/')
    expect(md.startsWith('---\nname: recipes\n')).toBe(true)
    expect(md).toContain('description:')
    expect(md).toContain('https://recipes.example.com`')
    expect(md).not.toContain('https://recipes.example.com//')
  })

  it('never embeds a token', () => {
    expect(recipesSkillMarkdown('https://x.example.com')).not.toMatch(/eyJ[A-Za-z0-9_-]{10,}/)
  })

  it('walks through claim, complete and fail', () => {
    const md = recipesSkillMarkdown('https://x.example.com')
    for (const step of ['/claim', '/complete', '/fail', 'status=queued']) expect(md).toContain(step)
  })

  it('zips to recipes/SKILL.md', () => {
    const files = unzipSync(recipesSkillZip('https://x.example.com'))
    expect(Object.keys(files)).toEqual(['recipes/SKILL.md'])
    expect(strFromU8(files['recipes/SKILL.md'])).toContain('name: recipes')
  })
})
