import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from './client'

function respond(status: number, body?: unknown) {
  return Promise.resolve(new Response(body === undefined ? null : JSON.stringify(body), { status }))
}

describe('api client', () => {
  beforeEach(() => localStorage.clear())
  afterEach(() => vi.restoreAllMocks())

  it('sends the bearer token when signed in', async () => {
    api.setToken('abc')
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(200, { ok: true }))
    await api.get('/api/recipes')
    const init = fetchMock.mock.calls[0][1] as RequestInit
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer abc')
  })

  it('sends no Authorization header when signed out', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(200, {}))
    await api.get('/api/health')
    const init = fetchMock.mock.calls[0][1] as RequestInit
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined()
  })

  it('clears the token on 401 without reloading the page', async () => {
    api.setToken('stale')
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(401, { detail: 'nope' }))
    await expect(api.get('/api/recipes')).rejects.toBeInstanceOf(ApiError)
    expect(api.getToken()).toBeNull()
  })

  it('does not treat a failed login as an expired session', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(401, { detail: 'Invalid email or password' }))
    await expect(api.post('/api/auth/login', {})).rejects.toThrow('Invalid email or password')
  })

  it("surfaces the server's message", async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(422, { detail: 'That address is not a public website.' }))
    await expect(api.post('/api/imports/url', { url: 'x' })).rejects.toThrow('That address is not a public website.')
  })

  it('reads the first message of a validation error list', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(422, { detail: [{ msg: 'Field required' }] }))
    await expect(api.post('/api/recipes', {})).rejects.toThrow('Field required')
  })

  it('returns undefined for 204', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(204))
    await expect(api.delete('/api/recipes/1')).resolves.toBeUndefined()
  })

  it('uploads form data without forcing a JSON content type', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(201, { id: '1' }))
    const form = new FormData()
    form.append('file', new Blob(['x']), 'x.jpg')
    await api.upload('/api/recipes/1/photos', form)
    const init = fetchMock.mock.calls[0][1] as RequestInit
    expect(init.body).toBe(form)
    expect((init.headers as Record<string, string>)['Content-Type']).toBeUndefined()
  })
})
