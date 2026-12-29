import { describe, expect, it } from 'vitest'
import { matchPath } from './useRouter'

describe('matchPath', () => {
  it('extracts params', () => {
    expect(matchPath('/recipes/:id', '/recipes/abc123')).toEqual({ id: 'abc123' })
    expect(matchPath('/reset-password/:token', '/reset-password/xyz')).toEqual({ token: 'xyz' })
  })

  it('rejects a different shape', () => {
    expect(matchPath('/recipes/:id', '/recipes')).toBeNull()
    expect(matchPath('/recipes/:id', '/recipes/a/edit')).toBeNull()
    expect(matchPath('/recipes/:id/edit', '/recipes/a/view')).toBeNull()
  })

  it('ignores trailing slashes', () => {
    expect(matchPath('/recipes/:id', '/recipes/abc/')).toEqual({ id: 'abc' })
  })
})
