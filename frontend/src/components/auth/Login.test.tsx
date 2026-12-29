import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../context/AuthContext'
import Login from './Login'

function respond(status: number, body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }))
}

describe('Login', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('shows an error for wrong credentials', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => respond(401, { detail: 'Invalid email or password' }))
    render(<AuthProvider><Login /></AuthProvider>)
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'wrong-password')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Wrong email or password.')
    expect(localStorage.getItem('token')).toBeNull()
  })

  it('stores the token after a good login', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(input => {
      const url = String(input)
      if (url.endsWith('/api/auth/login')) return respond(200, { access_token: 'tok', token_type: 'bearer' })
      return respond(200, { id: '1', name: 'Cook', email: 'a@example.com' })
    })
    render(<AuthProvider><Login /></AuthProvider>)
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'password123')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
    await vi.waitFor(() => expect(localStorage.getItem('token')).toBe('tok'))
    expect(fetchMock).toHaveBeenCalled()
  })
})
