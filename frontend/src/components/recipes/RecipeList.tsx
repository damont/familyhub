import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import type { RecipeList as RecipeListData, TagCount } from '../../types'
import { inputCls, btnPrimary } from '../layout/styles'
import Icon from '../layout/Icon'
import RecipeCard from './RecipeCard'

interface Props {
  search: string
  navigate: (to: string, replace?: boolean) => void
}

const PAGE = 30

export default function RecipeList({ search, navigate }: Props) {
  const params = new URLSearchParams(search)
  const q = params.get('q') ?? ''
  const tag = params.get('tag') ?? ''
  const favorite = params.get('favorite') === '1'
  const review = params.get('review') === '1'
  const quick = params.get('quick') === '1'
  const sort = params.get('sort') ?? 'recent'

  const [text, setText] = useState(q)
  const [data, setData] = useState<RecipeListData | null>(null)
  const [tags, setTags] = useState<TagCount[]>([])
  const [error, setError] = useState('')
  const [loadingMore, setLoadingMore] = useState(false)

  // The URL is the source of truth for filters, so back/forward and shared links work.
  const setFilter = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(search)
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    const qs = next.toString()
    navigate(`/recipes${qs ? `?${qs}` : ''}`, true)
  }

  useEffect(() => {
    const t = setTimeout(() => { if (text !== q) setFilter({ q: text.trim() || null }) }, 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text])

  useEffect(() => {
    api.get<TagCount[]>('/api/recipes/tags').then(setTags).catch(() => setTags([]))
  }, [])

  const query = new URLSearchParams()
  if (q) query.set('q', q)
  if (tag) query.set('tag', tag)
  if (favorite) query.set('favorite', 'true')
  if (review) query.set('needs_review', 'true')
  if (quick) query.set('max_minutes', '30')
  query.set('sort', sort)
  query.set('limit', String(PAGE))
  const queryString = query.toString()

  useEffect(() => {
    let live = true
    setError('')
    api.get<RecipeListData>(`/api/recipes?${queryString}`)
      .then(res => live && setData(res))
      .catch(err => live && setError(err instanceof Error ? err.message : 'Could not load recipes.'))
    return () => { live = false }
  }, [queryString])

  const loadMore = async () => {
    if (!data) return
    setLoadingMore(true)
    try {
      const more = await api.get<RecipeListData>(`/api/recipes?${queryString}&skip=${data.items.length}`)
      setData({ ...more, items: [...data.items, ...more.items] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load more.')
    } finally {
      setLoadingMore(false)
    }
  }

  const chip = (active: boolean) =>
    `shrink-0 px-4 rounded-full text-sm font-semibold border min-h-[44px] ${active ? 'bg-[var(--header-bg)] border-[var(--header-bg)] text-white' : 'bg-[var(--bg-surface)] border-[var(--border-color)]'}`

  const filtering = Boolean(q || tag || favorite || review || quick)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-3xl sm:text-4xl font-extrabold">What’s cooking?</h1>
        <a href="/add" onClick={e => { e.preventDefault(); navigate('/add') }} className={`${btnPrimary} gap-2 max-sm:hidden`}>
          <Icon name="plus" size={18} />
          Add a recipe
        </a>
      </div>

      <div className="flex gap-2">
        <input
          type="search"
          aria-label="Search recipes"
          placeholder="Search recipes"
          value={text}
          onChange={e => setText(e.target.value)}
          className={inputCls}
        />
        <div className="w-28 shrink-0">
          <select aria-label="Sort" value={sort} onChange={e => setFilter({ sort: e.target.value === 'recent' ? null : e.target.value })} className={inputCls}>
            <option value="recent">Newest</option>
            <option value="title">A–Z</option>
            <option value="time">Quickest</option>
            <option value="updated">Edited</option>
          </select>
        </div>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-1 -mx-4 px-4">
        <button className={chip(!(favorite || review || quick || tag))} onClick={() => setFilter({ favorite: null, review: null, quick: null, tag: null })}>All</button>
        <button className={chip(favorite)} aria-pressed={favorite} onClick={() => setFilter({ favorite: favorite ? null : '1' })}>Favorites</button>
        <button className={chip(quick)} aria-pressed={quick} onClick={() => setFilter({ quick: quick ? null : '1' })}>30 min or less</button>
        <button className={chip(review)} onClick={() => setFilter({ review: review ? null : '1' })}>Check over</button>
        {tags.slice(0, 20).map(t => (
          <button key={t.tag} className={chip(tag === t.tag)} onClick={() => setFilter({ tag: tag === t.tag ? null : t.tag })}>
            {t.tag} <span className="opacity-70">{t.count}</span>
          </button>
        ))}
      </div>

      {error && <p role="alert" className="text-[var(--danger)] text-sm">{error}</p>}
      {!data && !error && <p className="text-[var(--text-secondary)]">Loading…</p>}

      {data && data.items.length === 0 && (
        <div className="text-center py-12 space-y-3">
          <div className="flex justify-center text-[var(--accent)]"><Icon name="pot" size={56} /></div>
          <p className="text-[var(--text-secondary)]">{filtering ? 'No recipes match.' : 'Your recipe box is empty.'}</p>
          {!filtering && (
            <a href="/add" onClick={e => { e.preventDefault(); navigate('/add') }} className={btnPrimary}>Add your first recipe</a>
          )}
        </div>
      )}

      {data && data.items.length > 0 && (
        <>
          <p className="text-xs text-[var(--text-muted)]">{data.total} {data.total === 1 ? 'recipe' : 'recipes'}</p>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map(r => <RecipeCard key={r.id} recipe={r} onOpen={id => navigate(`/recipes/${id}`)} />)}
          </div>
          {data.items.length < data.total && (
            <div className="text-center">
              <button onClick={loadMore} disabled={loadingMore} className="px-4 py-2 text-[var(--accent)] min-h-[44px]">
                {loadingMore ? 'Loading…' : 'Show more'}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
