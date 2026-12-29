import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { api } from '../api/client'
import type { User } from '../types'

interface AuthContextType {
  isAuthenticated: boolean
  isLoading: boolean
  user: User | null
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  loginWithGoogle: (idToken: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    if (!api.isAuthenticated()) {
      setIsLoading(false)
      return
    }
    api.get<User>('/api/auth/me')
      .then(setUser)
      .catch(() => api.clearToken())
      .finally(() => setIsLoading(false))
  }, [])

  const startSession = async (token: string) => {
    api.setToken(token)
    setUser(await api.get<User>('/api/auth/me'))
  }

  const login = async (email: string, password: string) => {
    const res = await api.post<{ access_token: string }>('/api/auth/login', { email, password })
    await startSession(res.access_token)
  }

  const register = async (name: string, email: string, password: string) => {
    const res = await api.post<{ access_token: string }>('/api/auth/register', { name, email, password })
    await startSession(res.access_token)
  }

  const loginWithGoogle = async (idToken: string) => {
    const res = await api.post<{ access_token: string }>('/api/auth/google', { id_token: idToken })
    await startSession(res.access_token)
  }

  const logout = () => {
    api.clearToken()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ isAuthenticated: !!user, isLoading, user, login, register, loginWithGoogle, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext)!
