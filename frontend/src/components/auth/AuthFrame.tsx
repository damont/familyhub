import type { ReactNode } from 'react'
import Logo from '../layout/Logo'

interface Props {
  title: string
  subtitle?: string
  children: ReactNode
}

export default function AuthFrame({ title, subtitle, children }: Props) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg-main)] px-4 py-8">
      <div className="w-full max-w-sm space-y-4">
        <div className="text-center space-y-1">
          <Logo className="w-20 h-20 mx-auto" />
          <h1 className="text-3xl font-extrabold text-[var(--text-primary)]">{title}</h1>
          {subtitle && <p className="text-sm text-[var(--text-secondary)]">{subtitle}</p>}
        </div>
        {children}
      </div>
    </div>
  )
}
