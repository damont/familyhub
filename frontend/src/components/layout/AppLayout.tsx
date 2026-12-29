import type { ReactNode } from 'react'
import Icon, { type IconName } from './Icon'
import Logo from './Logo'

interface Props {
  path: string
  navigate: (to: string) => void
  children: ReactNode
}

type Tab = { href: string; label: string; icon: IconName }

const TABS: Tab[] = [
  { href: '/today', label: 'Today', icon: 'home' },
  { href: '/calendar', label: 'Calendar', icon: 'cal' },
  { href: '/camps', label: 'Camps', icon: 'sun' },
  { href: '/meals', label: 'Meals', icon: 'pot' },
  { href: '/trips', label: 'Trips', icon: 'trip' },
  { href: '/recipes', label: 'Recipes', icon: 'book' },
  { href: '/family', label: 'Family', icon: 'user' },
]
// Phones fit five: the rest sit behind "More".
const PHONE: Tab[] = [...TABS.slice(0, 4), { href: '/more', label: 'More', icon: 'more' }]
export const MORE = TABS.slice(4)

const RECIPE_TABS = [
  { href: '/recipes', label: 'All recipes' },
  { href: '/add', label: 'Add' },
  { href: '/imports', label: 'Imports' },
]

export default function AppLayout({ path, navigate, children }: Props) {
  const link = (href: string) => (e: React.MouseEvent) => {
    e.preventDefault()
    navigate(href)
  }
  const under = (href: string) => path === href || path.startsWith(href + '/')
  const inRecipes = RECIPE_TABS.some(t => under(t.href))
  const active = (href: string) => (href === '/recipes' ? inRecipes : under(href))

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg-main)]">
      <header className="sticky top-0 z-20 bg-[var(--header-bg)] text-white px-4 sm:px-8 py-3 flex items-center gap-4">
        <a href="/today" onClick={link('/today')} className="flex items-center gap-3 font-display font-extrabold text-xl">
          <Logo />
          <span className="sm:max-lg:sr-only">Rabid Flamingos</span>
        </a>
        {/* From sm up the tabs live in the header; on phones they sit at the bottom. */}
        <nav className="hidden sm:flex flex-wrap items-center gap-1">
          {TABS.map(t => (
            <a
              key={t.href}
              href={t.href}
              onClick={link(t.href)}
              aria-current={active(t.href) ? 'page' : undefined}
              className={`flex items-center gap-2 px-3 min-h-[44px] rounded-full text-sm font-bold ${active(t.href) ? 'bg-[var(--accent)]' : 'hover:bg-white/10'}`}
            >
              <span className="max-md:hidden"><Icon name={t.icon} size={18} /></span>
              {t.label}
            </a>
          ))}
        </nav>
      </header>

      <main className="flex-1 w-full max-w-6xl mx-auto px-4 sm:px-8 py-5 pb-28 sm:pb-8 space-y-4">
        {inRecipes && (
          <nav aria-label="Recipes" className="flex gap-2">
            {RECIPE_TABS.map(t => (
              <a key={t.href} href={t.href} onClick={link(t.href)} aria-current={under(t.href) ? 'page' : undefined}
                className={`inline-flex items-center min-h-[44px] px-4 rounded-full text-sm font-bold border ${under(t.href) ? 'bg-[var(--header-bg)] border-[var(--header-bg)] text-white' : 'bg-[var(--bg-surface)] border-[var(--border-color)]'}`}>
                {t.label}
              </a>
            ))}
          </nav>
        )}
        {children}
      </main>

      <nav
        className="sm:hidden fixed bottom-0 inset-x-0 z-20 bg-[var(--header-bg)] grid grid-cols-5"
        style={{ paddingBottom: 'env(safe-area-inset-bottom)' }}
      >
        {PHONE.map(t => (
          <a
            key={t.href}
            href={t.href}
            onClick={link(t.href)}
            aria-current={active(t.href) ? 'page' : undefined}
            className={`flex flex-col items-center justify-center gap-1 min-h-[60px] text-xs font-bold ${active(t.href) ? 'text-[var(--header-active)]' : 'text-white'}`}
          >
            <Icon name={t.icon} size={22} />
            {t.label}
          </a>
        ))}
      </nav>
    </div>
  )
}
