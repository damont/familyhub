import { useEffect, useState } from 'react'

// Keeps the screen awake while cooking. Browsers drop the lock when the tab is hidden, so it's retaken on return.
export default function useWakeLock(key: string) {
  const supported = 'wakeLock' in navigator
  const [on, setOn] = useState(false)

  useEffect(() => setOn(false), [key])

  useEffect(() => {
    if (!on) return
    let lock: WakeLockSentinel | null = null
    let live = true
    const take = async () => {
      if (document.visibilityState !== 'visible') return
      try {
        const next = await navigator.wakeLock.request('screen')
        if (live) lock = next
        else await next.release()
      } catch {
        if (live) setOn(false) // e.g. battery saver
      }
    }
    void take()
    document.addEventListener('visibilitychange', take)
    return () => {
      live = false
      document.removeEventListener('visibilitychange', take)
      void lock?.release()
    }
  }, [on])

  return { supported, on, toggle: () => setOn(v => !v) }
}
