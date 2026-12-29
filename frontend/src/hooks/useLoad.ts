import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'

/** GET `path`, with `reload` after a change. A slow answer for an old path is ignored. */
export function useLoad<T>(path: string) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const latest = useRef(0)

  const reload = useCallback(async () => {
    const mine = ++latest.current
    try {
      const result = await api.get<T>(path)
      if (mine === latest.current) {
        setData(result)
        setError('')
      }
    } catch (err) {
      if (mine === latest.current) setError(err instanceof Error ? err.message : 'Could not load.')
    }
  }, [path])

  useEffect(() => { void reload() }, [reload])

  /** Run a change, show its error if it fails, then reload. Resolves false on failure. */
  const act = useCallback(async (change: () => Promise<unknown>) => {
    try {
      await change()
      await reload()
      return true
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save.')
      return false
    }
  }, [reload])

  return { data, error, reload, act }
}
