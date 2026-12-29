import { useCallback, useEffect, useState } from 'react'

interface RouterState {
  path: string
  /** The query string including the leading "?", or "" */
  search: string
  navigate: (to: string, replace?: boolean) => void
}

export function useRouter(): RouterState {
  const [location, setLocation] = useState(() => ({
    path: window.location.pathname,
    search: window.location.search,
  }))

  useEffect(() => {
    const onPopState = () => setLocation({ path: window.location.pathname, search: window.location.search })
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  const navigate = useCallback((to: string, replace = false) => {
    const url = new URL(to, window.location.origin)
    if (url.pathname === window.location.pathname && url.search === window.location.search) return
    const samePage = url.pathname === window.location.pathname
    if (replace) {
      window.history.replaceState({}, '', url.pathname + url.search)
    } else {
      window.history.pushState({}, '', url.pathname + url.search)
    }
    setLocation({ path: url.pathname, search: url.search })
    if (!samePage) window.scrollTo(0, 0)
  }, [])

  return { path: location.path, search: location.search, navigate }
}

export function matchPath(pattern: string, path: string): Record<string, string> | null {
  const patternParts = pattern.split('/').filter(Boolean)
  const pathParts = path.split('/').filter(Boolean)
  if (patternParts.length !== pathParts.length) return null
  const params: Record<string, string> = {}
  for (let i = 0; i < patternParts.length; i++) {
    if (patternParts[i].startsWith(':')) {
      params[patternParts[i].slice(1)] = pathParts[i]
    } else if (patternParts[i] !== pathParts[i]) {
      return null
    }
  }
  return params
}
