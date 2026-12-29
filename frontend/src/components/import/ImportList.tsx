import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api/client'
import type { ImportStatus, RecipeImport } from '../../types'
import { btnSecondary, cardCls } from '../layout/styles'
import AuthImage from '../recipes/AuthImage'

interface Props {
  navigate: (to: string, replace?: boolean) => void
}

const LABEL: Record<ImportStatus, string> = {
  queued: 'Waiting to be read',
  processing: 'Being read now',
  done: 'Done',
  failed: 'Could not be read',
}

const COLOR: Record<ImportStatus, string> = {
  queued: 'text-[var(--warning)]',
  processing: 'text-[var(--accent)]',
  done: 'text-[var(--success)]',
  failed: 'text-[var(--danger)]',
}

export default function ImportList({ navigate }: Props) {
  const [items, setItems] = useState<RecipeImport[] | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    try {
      setItems(await api.get<RecipeImport[]>('/api/imports'))
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load imports.')
    }
  }, [])

  useEffect(() => { load() }, [load])

  // While anything is still in flight, keep checking so it turns into a recipe on its own.
  const waiting = items?.some(i => i.status === 'queued' || i.status === 'processing') ?? false
  useEffect(() => {
    if (!waiting) return
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
  }, [waiting, load])

  const act = async (fn: () => Promise<unknown>) => {
    try {
      await fn()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'That did not work.')
    }
  }

  return (
    <div className="space-y-4 max-w-2xl mx-auto">
      <h1 className="text-3xl font-extrabold">Imports</h1>
      <p className="text-sm text-[var(--text-secondary)]">Links and pictures you sent in. Pictures are read for you and show up as a recipe to check over.</p>
      {error && <p role="alert" className="text-[var(--danger)] text-sm">{error}</p>}
      {!items && !error && <p className="text-[var(--text-secondary)]">Loading…</p>}
      {items && items.length === 0 && (
        <div className="text-center py-10 space-y-3">
          <p className="text-[var(--text-secondary)]">Nothing waiting.</p>
          <a href="/add" onClick={e => { e.preventDefault(); navigate('/add') }} className="text-[var(--accent)]">Add a recipe</a>
        </div>
      )}
      <ul className="space-y-3">
        {items?.map(item => (
          <li key={item.id} className={`${cardCls} p-3 space-y-2`}>
            <div className="flex gap-3">
              {item.photo_ids[0] && <AuthImage photoId={item.photo_ids[0]} alt="" className="w-16 h-16 rounded-lg object-cover shrink-0" />}
              <div className="min-w-0 flex-1">
                <p className="font-medium truncate">{item.kind === 'url' ? item.url : `${item.photo_ids.length} ${item.photo_ids.length === 1 ? 'picture' : 'pictures'}`}</p>
                <p className={`text-sm ${COLOR[item.status]}`}>{LABEL[item.status]}</p>
                {item.message && <p className="text-sm text-[var(--text-secondary)]">{item.message}</p>}
                <p className="text-xs text-[var(--text-muted)]">{new Date(item.created_at).toLocaleString()}</p>
              </div>
            </div>
            <div className="flex gap-2">
              {item.status === 'done' && item.recipe_id && (
                <a href={`/recipes/${item.recipe_id}`} onClick={e => { e.preventDefault(); navigate(`/recipes/${item.recipe_id}`) }} className={`${btnSecondary} flex-1`}>Open recipe</a>
              )}
              {item.status === 'failed' && (
                <button className={`${btnSecondary} flex-1`} onClick={() => act(() => api.post(`/api/imports/${item.id}/retry`))}>Try again</button>
              )}
              {item.status !== 'done' && (
                <button className={btnSecondary} onClick={() => act(() => api.delete(`/api/imports/${item.id}`))}>Remove</button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
