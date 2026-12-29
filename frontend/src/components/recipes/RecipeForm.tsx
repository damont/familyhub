import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import { parseMinutes, splitLines, splitTags } from '../../lib/format'
import { shrinkImage } from '../../lib/image'
import type { Recipe } from '../../types'
import { btnPrimary, btnSecondary, inputCls } from '../layout/styles'
import AuthImage from './AuthImage'

interface Props {
  /** Present when editing; absent when writing a new recipe. */
  id?: string
  navigate: (to: string, replace?: boolean) => void
}

interface FormState {
  title: string
  description: string
  ingredients: string
  steps: string
  prep: string
  cook: string
  servings: string
  tags: string
  notes: string
}

const EMPTY: FormState = { title: '', description: '', ingredients: '', steps: '', prep: '', cook: '', servings: '', tags: '', notes: '' }

function fromRecipe(r: Recipe): FormState {
  return {
    title: r.title,
    description: r.description ?? '',
    ingredients: r.ingredients.map(i => i.raw).join('\n'),
    steps: r.steps.map(s => s.text).join('\n'),
    prep: r.prep_minutes?.toString() ?? '',
    cook: r.cook_minutes?.toString() ?? '',
    servings: r.servings ?? '',
    tags: r.tags.join(', '),
    notes: r.notes ?? '',
  }
}

export default function RecipeForm({ id, navigate }: Props) {
  const [form, setForm] = useState<FormState>(EMPTY)
  const [photoIds, setPhotoIds] = useState<string[]>([])
  const [loading, setLoading] = useState(Boolean(id))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!id) return
    api.get<Recipe>(`/api/recipes/${id}`)
      .then(r => { setForm(fromRecipe(r)); setPhotoIds(r.photo_ids) })
      .catch(err => setError(err instanceof Error ? err.message : 'Could not load this recipe.'))
      .finally(() => setLoading(false))
  }, [id])

  const set = (key: keyof FormState) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setForm({ ...form, [key]: e.target.value })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    // The API splits each ingredient line into quantity, unit and name; we only send the lines.
    const body = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      ingredients: splitLines(form.ingredients).map(raw => ({ raw })),
      steps: splitLines(form.steps).map(text => ({ text })),
      prep_minutes: parseMinutes(form.prep),
      cook_minutes: parseMinutes(form.cook),
      servings: form.servings.trim() || null,
      tags: splitTags(form.tags),
      notes: form.notes.trim() || null,
    }
    try {
      const saved = id
        ? await api.put<Recipe>(`/api/recipes/${id}`, { ...body, photo_ids: photoIds })
        : await api.post<Recipe>('/api/recipes', body)
      navigate(`/recipes/${saved.id}`, true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save.')
      setBusy(false)
    }
  }

  const addPhoto = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file || !id) return
    setBusy(true)
    setError('')
    try {
      const data = new FormData()
      data.append('file', await shrinkImage(file))
      const photo = await api.upload<{ id: string }>(`/api/recipes/${id}/photos`, data)
      setPhotoIds([...photoIds, photo.id])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not upload that picture.')
    } finally {
      setBusy(false)
    }
  }

  const makeCover = (photoId: string) => setPhotoIds([photoId, ...photoIds.filter(p => p !== photoId)])
  const removePhoto = (photoId: string) => setPhotoIds(photoIds.filter(p => p !== photoId))

  if (loading) return <p className="text-[var(--text-secondary)]">Loading…</p>

  const label = 'block text-sm font-medium text-[var(--text-secondary)] mb-1'

  return (
    <form onSubmit={submit} className="space-y-4 max-w-2xl mx-auto">
      <h1 className="text-3xl font-extrabold">{id ? 'Edit recipe' : 'Write a recipe'}</h1>
      {error && <p role="alert" className="text-[var(--danger)] text-sm">{error}</p>}

      <div>
        <label htmlFor="title" className={label}>Title</label>
        <input id="title" value={form.title} onChange={set('title')} className={inputCls} required maxLength={200} />
      </div>
      <div>
        <label htmlFor="description" className={label}>Description</label>
        <textarea id="description" value={form.description} onChange={set('description')} rows={2} className={inputCls} />
      </div>
      <div>
        <label htmlFor="ingredients" className={label}>Ingredients (one per line)</label>
        <textarea id="ingredients" value={form.ingredients} onChange={set('ingredients')} rows={8} className={inputCls} placeholder={'2 cups flour\n1 tsp salt\n3 eggs'} />
      </div>
      <div>
        <label htmlFor="steps" className={label}>Steps (one per line)</label>
        <textarea id="steps" value={form.steps} onChange={set('steps')} rows={8} className={inputCls} />
      </div>
      <div className="grid grid-cols-3 gap-3">
        <div>
          <label htmlFor="prep" className={label}>Prep (min)</label>
          <input id="prep" inputMode="numeric" value={form.prep} onChange={set('prep')} className={inputCls} />
        </div>
        <div>
          <label htmlFor="cook" className={label}>Cook (min)</label>
          <input id="cook" inputMode="numeric" value={form.cook} onChange={set('cook')} className={inputCls} />
        </div>
        <div>
          <label htmlFor="servings" className={label}>Serves</label>
          <input id="servings" value={form.servings} onChange={set('servings')} className={inputCls} />
        </div>
      </div>
      <div>
        <label htmlFor="tags" className={label}>Tags (comma separated)</label>
        <input id="tags" value={form.tags} onChange={set('tags')} className={inputCls} placeholder="dinner, chicken, quick" />
      </div>
      <div>
        <label htmlFor="notes" className={label}>Notes</label>
        <textarea id="notes" value={form.notes} onChange={set('notes')} rows={3} className={inputCls} />
      </div>

      {id ? (
        <div>
          <p className={label}>Pictures</p>
          <div className="flex flex-wrap gap-3">
            {photoIds.map((p, i) => (
              <div key={p} className="w-24 space-y-1">
                <AuthImage photoId={p} alt={`Picture ${i + 1}`} className="w-24 h-24 object-cover rounded-lg" />
                <div className="flex justify-between text-xs">
                  {i === 0 ? <span className="text-[var(--accent)]">Cover</span> : <button type="button" onClick={() => makeCover(p)} className="text-[var(--text-secondary)] min-h-[32px]">Make cover</button>}
                  <button type="button" onClick={() => removePhoto(p)} className="text-[var(--danger)] min-h-[32px]">Remove</button>
                </div>
              </div>
            ))}
            <label className="w-24 h-24 rounded-lg border border-dashed border-[var(--border-color)] flex items-center justify-center text-3xl text-[var(--text-muted)] cursor-pointer">
              +
              <input type="file" accept="image/*" onChange={addPhoto} className="sr-only" aria-label="Add a picture" />
            </label>
          </div>
          <p className="text-xs text-[var(--text-muted)] mt-1">Removed pictures are deleted when you save.</p>
        </div>
      ) : (
        <p className="text-xs text-[var(--text-muted)]">You can add pictures after saving.</p>
      )}

      <div className="flex gap-2 pt-2">
        <button type="submit" disabled={busy} className={`${btnPrimary} flex-1`}>{busy ? 'Saving…' : 'Save'}</button>
        <button type="button" onClick={() => (id ? navigate(`/recipes/${id}`) : navigate('/recipes'))} className={btnSecondary}>Cancel</button>
      </div>
    </form>
  )
}
