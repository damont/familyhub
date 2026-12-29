import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import { formatMinutes, groupBy } from '../../lib/format'
import type { Recipe } from '../../types'
import { btnDanger, btnPrimary, btnSecondary } from '../layout/styles'
import AuthImage from './AuthImage'
import Icon from '../layout/Icon'
import Placeholder from './placeholder'
import useWakeLock from './useWakeLock'

interface Props {
  id: string
  navigate: (to: string, replace?: boolean) => void
}

export default function RecipeDetail({ id, navigate }: Props) {
  const [recipe, setRecipe] = useState<Recipe | null>(null)
  const [error, setError] = useState('')
  const [checked, setChecked] = useState<Set<number>>(new Set())
  const [photoIndex, setPhotoIndex] = useState(0)
  const [busy, setBusy] = useState(false)
  const cooking = useWakeLock(id)

  useEffect(() => {
    let live = true
    setRecipe(null)
    setError('')
    setChecked(new Set())
    setPhotoIndex(0)
    api.get<Recipe>(`/api/recipes/${id}`)
      .then(r => live && setRecipe(r))
      .catch(err => live && setError(err instanceof Error ? err.message : 'Could not load this recipe.'))
    return () => { live = false }
  }, [id])

  if (error) {
    return (
      <div className="space-y-3">
        <p role="alert" className="text-[var(--danger)]">{error}</p>
        <a href="/recipes" onClick={e => { e.preventDefault(); navigate('/recipes') }} className="text-[var(--accent)]">Back to recipes</a>
      </div>
    )
  }
  if (!recipe) return <p className="text-[var(--text-secondary)]">Loading…</p>

  const patch = async (body: Record<string, unknown>) => {
    setBusy(true)
    try {
      setRecipe(await api.put<Recipe>(`/api/recipes/${id}`, body))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save.')
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!window.confirm(`Delete "${recipe.title}"? This can't be undone.`)) return
    setBusy(true)
    try {
      await api.delete(`/api/recipes/${id}`)
      navigate('/recipes', true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete.')
      setBusy(false)
    }
  }

  const toggle = (i: number) => {
    const next = new Set(checked)
    if (next.has(i)) next.delete(i)
    else next.add(i)
    setChecked(next)
  }

  const meta = [
    recipe.prep_minutes ? `Prep ${formatMinutes(recipe.prep_minutes)}` : '',
    recipe.cook_minutes ? `Cook ${formatMinutes(recipe.cook_minutes)}` : '',
    recipe.total_minutes ? `Total ${formatMinutes(recipe.total_minutes)}` : '',
    recipe.servings ? (/^\d/.test(recipe.servings) ? `Serves ${recipe.servings}` : recipe.servings) : '',
  ].filter(Boolean)

  let ingredientIndex = 0

  return (
    <article className="space-y-5 max-w-3xl mx-auto">
      <a href="/recipes" onClick={e => { e.preventDefault(); window.history.length > 1 ? window.history.back() : navigate('/recipes') }} className="inline-flex items-center min-h-[44px] px-4 rounded-full bg-[var(--bg-surface)] border border-[var(--border-color)] text-sm font-bold">← All recipes</a>

      {recipe.needs_review && (
        <div className="p-3 rounded-xl bg-[var(--selected-bg)] border border-[var(--accent)] space-y-2">
          <p className="text-sm text-[var(--text-primary)]">
            {recipe.source.kind === 'manual' ? 'Please check this over.' : 'This was read automatically. Check the ingredients and steps against the original.'}
          </p>
          <button className={btnPrimary} disabled={busy} onClick={() => patch({ needs_review: false })}>Looks good</button>
        </div>
      )}

      {recipe.photo_ids.length === 0 && <Placeholder seed={recipe.id} className="w-full h-44 rounded-2xl" />}

      {recipe.photo_ids.length > 0 && (
        <div className="space-y-2">
          <AuthImage photoId={recipe.photo_ids[photoIndex]} alt={recipe.title} className="w-full max-h-[70vh] object-contain rounded-xl bg-[var(--bg-surface)]" />
          {recipe.photo_ids.length > 1 && (
            <div className="flex gap-2 overflow-x-auto">
              {recipe.photo_ids.map((p, i) => (
                <button key={p} onClick={() => setPhotoIndex(i)} aria-label={`Photo ${i + 1}`} className={`shrink-0 rounded-lg overflow-hidden border-2 ${i === photoIndex ? 'border-[var(--accent)]' : 'border-transparent'}`}>
                  <AuthImage photoId={p} alt="" className="w-16 h-16 object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      <header className="space-y-2">
        <div className="flex items-start gap-2">
          <h1 className="text-3xl font-extrabold flex-1 break-words">{recipe.title}</h1>
          <button
            aria-label={recipe.favorite ? 'Remove from favorites' : 'Add to favorites'}
            aria-pressed={recipe.favorite}
            disabled={busy}
            onClick={() => patch({ favorite: !recipe.favorite })}
            className="flex items-center justify-center min-w-[44px] min-h-[44px] text-[var(--accent)]"
          >
            <Icon name="heart" size={26} filled={recipe.favorite} />
          </button>
        </div>
        {recipe.description && <p className="text-[var(--text-secondary)]">{recipe.description}</p>}
        {meta.length > 0 && <p className="text-sm text-[var(--text-secondary)]">{meta.join(' · ')}</p>}
        <div className="flex items-center gap-1" role="group" aria-label="Rating">
          {[1, 2, 3, 4, 5].map(n => (
            <button key={n} disabled={busy} aria-label={`${n} star${n > 1 ? 's' : ''}`} onClick={() => patch({ rating: recipe.rating === n ? null : n })} className="text-2xl min-w-[40px] min-h-[40px] text-[var(--accent)]">
              {recipe.rating && n <= recipe.rating ? '★' : '☆'}
            </button>
          ))}
        </div>
        {recipe.tags.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {recipe.tags.map(t => (
              <a key={t} href={`/recipes?tag=${encodeURIComponent(t)}`} onClick={e => { e.preventDefault(); navigate(`/recipes?tag=${encodeURIComponent(t)}`) }} className="text-xs px-2.5 py-1 rounded-full bg-[var(--bg-raised)] text-[var(--text-secondary)]">{t}</a>
            ))}
          </div>
        )}
        {recipe.source.url && (
          <p className="text-sm">
            <a href={recipe.source.url} target="_blank" rel="noopener noreferrer" className="text-[var(--accent)]">
              {recipe.source.site ?? 'Original'}{recipe.source.author ? ` · ${recipe.source.author}` : ''} ↗
            </a>
          </p>
        )}
      </header>

      {cooking.supported && (
        <div className="space-y-1">
          <button className={`${cooking.on ? btnSecondary : btnPrimary} w-full gap-2`} aria-pressed={cooking.on} onClick={cooking.toggle}>
            <Icon name="pot" size={18} />
            {cooking.on ? 'Done cooking' : 'Start cooking'}
          </button>
          {cooking.on && <p role="status" className="text-sm text-center text-[var(--teal)]">Your screen will stay on.</p>}
        </div>
      )}

      <section>
        <h2 className="text-xl font-semibold mb-2">Ingredients</h2>
        {recipe.ingredients.length === 0 ? (
          <p className="text-[var(--text-muted)] text-sm">None listed.</p>
        ) : (
          groupBy(recipe.ingredients).map((g, gi) => (
            <div key={gi} className="mb-3">
              {g.group && <h3 className="text-sm font-medium text-[var(--text-secondary)] mb-1">{g.group}</h3>}
              <ul className="space-y-1">
                {g.items.map(item => {
                  const i = ingredientIndex++
                  const done = checked.has(i)
                  return (
                    <li key={i}>
                      <label className="flex items-start gap-3 py-2 min-h-[44px] text-[17px] cursor-pointer">
                        <input type="checkbox" checked={done} onChange={() => toggle(i)} className="mt-1 w-5 h-5 accent-[var(--accent)]" />
                        <span className={done ? 'line-through text-[var(--text-muted)]' : ''}>{item.raw}</span>
                      </label>
                    </li>
                  )
                })}
              </ul>
            </div>
          ))
        )}
      </section>

      <section>
        <h2 className="text-xl font-semibold mb-2">Steps</h2>
        {recipe.steps.length === 0 ? (
          <p className="text-[var(--text-muted)] text-sm">None listed.</p>
        ) : (
          (() => {
            let n = 0
            return groupBy(recipe.steps).map((g, gi) => (
              <div key={gi} className="mb-3">
                {g.group && <h3 className="text-sm font-medium text-[var(--text-secondary)] mb-1">{g.group}</h3>}
                <ol className="space-y-3">
                  {g.items.map(step => {
                    n += 1
                    return (
                      <li key={n} className="flex gap-3">
                        <span className="shrink-0 w-8 h-8 rounded-full bg-[var(--accent)] text-white text-sm font-semibold flex items-center justify-center">{n}</span>
                        <p className="flex-1 text-[17px] leading-relaxed">{step.text}</p>
                      </li>
                    )
                  })}
                </ol>
              </div>
            ))
          })()
        )}
      </section>

      {recipe.notes && (
        <section>
          <h2 className="text-xl font-semibold mb-2">Notes</h2>
          <p className="whitespace-pre-wrap text-[var(--text-secondary)]">{recipe.notes}</p>
        </section>
      )}

      <div className="flex gap-2 pt-2">
        <a href={`/recipes/${id}/edit`} onClick={e => { e.preventDefault(); navigate(`/recipes/${id}/edit`) }} className={`${btnSecondary} flex-1`}>Edit</a>
        <button onClick={remove} disabled={busy} className={btnDanger}>Delete</button>
      </div>
    </article>
  )
}
