import { useState } from 'react'
import { api } from '../../api/client'
import Icon, { type IconName } from '../layout/Icon'
import { shrinkImage } from '../../lib/image'
import type { RecipeImport } from '../../types'
import { btnPrimary, btnSecondary, cardCls, inputCls } from '../layout/styles'

interface Props {
  navigate: (to: string, replace?: boolean) => void
}

function Heading({ icon, title }: { icon: IconName; title: string }) {
  return (
    <div className="flex items-center gap-3">
      <span className="w-12 h-12 rounded-2xl bg-[var(--selected-bg)] text-[var(--accent)] flex items-center justify-center shrink-0">
        <Icon name={icon} size={24} />
      </span>
      <h2 className="font-semibold text-xl">{title}</h2>
    </div>
  )
}

export default function AddRecipe({ navigate }: Props) {
  const [url, setUrl] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [busy, setBusy] = useState<'url' | 'photos' | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const importLink = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setNotice('')
    setBusy('url')
    try {
      const res = await api.post<RecipeImport>('/api/imports/url', { url: url.trim() })
      if (res.status === 'done' && res.recipe_id) {
        navigate(`/recipes/${res.recipe_id}`)
      } else {
        setNotice(res.message ?? 'Saved to be read.')
        setUrl('')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not import that link.')
    } finally {
      setBusy(null)
    }
  }

  const importPhotos = async (e: React.FormEvent) => {
    e.preventDefault()
    if (files.length === 0) return
    setError('')
    setNotice('')
    setBusy('photos')
    try {
      const form = new FormData()
      for (const file of files) form.append('files', await shrinkImage(file))
      await api.upload<RecipeImport>('/api/imports/images', form)
      navigate('/imports')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not upload the pictures.')
      setBusy(null)
    }
  }

  const pick = (e: React.ChangeEvent<HTMLInputElement>) => {
    const picked = Array.from(e.target.files ?? [])
    e.target.value = ''
    setFiles(prev => [...prev, ...picked].slice(0, 8))
  }

  return (
    <div className="space-y-5 max-w-2xl mx-auto">
      <h1 className="text-3xl font-extrabold">Add a recipe</h1>
      {error && <p role="alert" className="text-[var(--danger)] text-sm">{error}</p>}
      {notice && <p role="status" className="text-sm text-[var(--accent)]">{notice} <a href="/imports" onClick={e => { e.preventDefault(); navigate('/imports') }} className="underline">See imports</a></p>}

      <section className={`${cardCls} p-4 space-y-3`}>
        <Heading icon="camera" title="From pictures" />
        <p className="text-sm text-[var(--text-secondary)]">Photograph a cookbook page or a recipe card. It is read for you and added as a recipe to check over; usually under a minute, longer if it waits for your agent.</p>
        <form onSubmit={importPhotos} className="space-y-3">
          <div className="flex gap-2">
            <label className={`${btnSecondary} flex-1 cursor-pointer`}>
              Take a photo
              <input type="file" accept="image/*" capture="environment" onChange={pick} className="sr-only" aria-label="Take a photo" />
            </label>
            <label className={`${btnSecondary} flex-1 cursor-pointer`}>
              Choose pictures
              <input type="file" accept="image/*" multiple onChange={pick} className="sr-only" aria-label="Choose pictures" />
            </label>
          </div>
          {files.length > 0 && (
            <ul className="space-y-1">
              {files.map((f, i) => (
                <li key={`${f.name}-${i}`} className="flex items-center justify-between text-sm text-[var(--text-secondary)] min-h-[36px]">
                  <span className="truncate">{f.name}</span>
                  <button type="button" onClick={() => setFiles(files.filter((_, j) => j !== i))} className="text-[var(--danger)] px-2 min-h-[36px]" aria-label={`Remove ${f.name}`}>Remove</button>
                </li>
              ))}
            </ul>
          )}
          <p className="text-xs text-[var(--text-muted)]">Several pictures are treated as pages of one recipe (up to 8).</p>
          <button type="submit" disabled={busy !== null || files.length === 0} className={`${btnPrimary} w-full`}>
            {busy === 'photos' ? 'Uploading…' : `Send ${files.length || ''} ${files.length === 1 ? 'picture' : 'pictures'}`.replace('  ', ' ')}
          </button>
        </form>
      </section>

      <section className={`${cardCls} p-4 space-y-3`}>
        <Heading icon="link" title="From a web link" />
        <p className="text-sm text-[var(--text-secondary)]">Paste the address of a recipe page. We pull out the ingredients and steps for you.</p>
        <form onSubmit={importLink} className="space-y-3">
          <input type="url" inputMode="url" aria-label="Recipe link" placeholder="https://…" value={url} onChange={e => setUrl(e.target.value)} className={inputCls} required />
          <button type="submit" disabled={busy !== null} className={`${btnPrimary} w-full`}>{busy === 'url' ? 'Reading the page…' : 'Import from link'}</button>
        </form>
      </section>

      <section className={`${cardCls} p-4 space-y-3`}>
        <Heading icon="pen" title="Write it yourself" />
        <button onClick={() => navigate('/recipes/new')} className={`${btnSecondary} w-full`}>Start a blank recipe</button>
      </section>
    </div>
  )
}
