import Icon from '../layout/Icon'

const TINTS = [
  'bg-[var(--selected-bg)] text-[var(--accent)]',
  'bg-[var(--teal-bg)] text-[var(--teal)]',
  'bg-[var(--sun-bg)] text-[var(--sun)]',
]

// Stands in for a recipe with no picture. The colour follows the recipe, so it stays put.
export default function Placeholder({ seed, className }: { seed: string; className: string }) {
  const sum = [...seed].reduce((n, c) => n + c.charCodeAt(0), 0)
  return (
    <div className={`${className} ${TINTS[sum % TINTS.length]} flex items-center justify-center`} aria-hidden>
      <Icon name="pot" size={48} />
    </div>
  )
}
