export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** Turn an API error body into one readable sentence. */
function messageFrom(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: string }
    if (first?.msg) return first.msg
  }
  return `Something went wrong (${status})`
}

class ApiClient {
  private baseUrl = ''

  getToken(): string | null {
    return localStorage.getItem('token')
  }

  setToken(token: string) {
    localStorage.setItem('token', token)
  }

  clearToken() {
    localStorage.removeItem('token')
  }

  isAuthenticated(): boolean {
    return this.getToken() !== null
  }

  private headers(json: boolean): Record<string, string> {
    const headers: Record<string, string> = {}
    if (json) headers['Content-Type'] = 'application/json'
    const token = this.getToken()
    if (token) headers['Authorization'] = `Bearer ${token}`
    return headers
  }

  private async send(method: string, path: string, body?: unknown, form?: FormData): Promise<Response> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers: this.headers(form === undefined),
      body: form ?? (body === undefined ? undefined : JSON.stringify(body)),
    })
    if (res.status === 401 && this.getToken() !== null) {
      this.clearToken()
      throw new ApiError(401, 'Your session ended. Please sign in again.')
    }
    if (!res.ok) {
      let parsed: unknown = null
      try {
        parsed = await res.json()
      } catch {
        // not JSON; fall through to the generic message
      }
      throw new ApiError(res.status, messageFrom(parsed, res.status))
    }
    return res
  }

  private async request<T>(method: string, path: string, body?: unknown): Promise<T> {
    const res = await this.send(method, path, body)
    if (res.status === 204) return undefined as T
    return res.json()
  }

  get<T>(path: string) { return this.request<T>('GET', path) }
  post<T>(path: string, body?: unknown) { return this.request<T>('POST', path, body ?? {}) }
  put<T>(path: string, body: unknown) { return this.request<T>('PUT', path, body) }
  delete<T>(path: string) { return this.request<T>('DELETE', path) }

  async upload<T>(path: string, form: FormData): Promise<T> {
    const res = await this.send('POST', path, undefined, form)
    return res.json()
  }

  /** Fetch protected bytes (photos need the Authorization header, so <img src> can't be used directly). */
  async blob(path: string): Promise<Blob> {
    const res = await this.send('GET', path)
    return res.blob()
  }
}

export const api = new ApiClient()
