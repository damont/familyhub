import { useEffect, useState } from 'react'
import { api } from '../../api/client'

// Photos are protected, so they're fetched with the token and shown from a local blob URL.
const cache = new Map<string, Promise<string>>()

function photoUrl(photoId: string): Promise<string> {
  let found = cache.get(photoId)
  if (!found) {
    found = api.blob(`/api/photos/${photoId}`).then(blob => URL.createObjectURL(blob))
    found.catch(() => cache.delete(photoId))
    cache.set(photoId, found)
  }
  return found
}

interface Props {
  photoId: string | null | undefined
  alt: string
  className?: string
  fallback?: React.ReactNode
}

export default function AuthImage({ photoId, alt, className, fallback }: Props) {
  const [src, setSrc] = useState<string | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let live = true
    setSrc(null)
    setFailed(false)
    if (photoId) {
      photoUrl(photoId).then(url => live && setSrc(url)).catch(() => live && setFailed(true))
    }
    return () => { live = false }
  }, [photoId])

  if (!photoId || failed) return <>{fallback ?? null}</>
  if (!src) return <div className={`${className ?? ''} bg-[var(--bg-raised)] animate-pulse`} aria-hidden />
  return <img src={src} alt={alt} className={className} loading="lazy" />
}
