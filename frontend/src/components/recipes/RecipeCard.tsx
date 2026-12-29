import type { RecipeSummary } from '../../types'
import { formatMinutes } from '../../lib/format'
import Icon from '../layout/Icon'
import AuthImage from './AuthImage'
import Placeholder from './placeholder'

interface Props {
  recipe: RecipeSummary
  onOpen: (id: string) => void
}

export default function RecipeCard({ recipe, onOpen }: Props) {
  const time = formatMinutes(recipe.total_minutes)
  return (
    <a
      href={`/recipes/${recipe.id}`}
      onClick={e => { e.preventDefault(); onOpen(recipe.id) }}
      className="flex flex-col overflow-hidden bg-[var(--bg-surface)] border border-[var(--border-color)] rounded-2xl hover:border-[var(--accent)]"
    >
      <AuthImage
        photoId={recipe.cover_photo_id}
        alt=""
        className="w-full h-40 object-cover"
        fallback={<Placeholder seed={recipe.id} className="w-full h-40" />}
      />
      <div className="p-4 space-y-1.5">
        <div className="flex items-start gap-2">
          <h3 className="font-display font-semibold text-lg leading-tight flex-1 min-w-0 break-words">{recipe.title}</h3>
          {recipe.favorite && (
            <span role="img" aria-label="Favorite" title="Favorite" className="text-[var(--accent)]"><Icon name="heart" filled /></span>
          )}
        </div>
        <p className="text-sm text-[var(--text-muted)]">
          {[time, recipe.ingredient_count ? `${recipe.ingredient_count} ingredients` : '', recipe.site].filter(Boolean).join(' · ')}
        </p>
        {(recipe.needs_review || recipe.tags.length > 0) && (
          <div className="flex flex-wrap gap-1">
            {recipe.needs_review && (
              <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-[var(--selected-bg)] text-[var(--accent)]">Check it over</span>
            )}
            {recipe.tags.slice(0, 4).map(t => (
              <span key={t} className="text-xs px-2.5 py-0.5 rounded-full bg-[var(--bg-raised)] text-[var(--text-secondary)]">{t}</span>
            ))}
          </div>
        )}
      </div>
    </a>
  )
}
