import { useEffect, useRef, type ReactNode } from 'react'
import { cardCls } from './styles'

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-3xl sm:text-4xl font-extrabold">{title}</h1>
      {children}
    </div>
  )
}

export function Panel({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className={`${cardCls} p-4 sm:p-5 space-y-3`}>
      {title && <h2 className="text-xl font-semibold">{title}</h2>}
      {children}
    </section>
  )
}

export function ErrorText({ message }: { message: string }) {
  return message ? <p role="alert" className="text-sm text-[var(--danger)]">{message}</p> : null
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block text-sm font-medium text-[var(--text-secondary)] space-y-1">
      <span>{label}</span>
      {children}
    </label>
  )
}

/** A native dialog: traps focus and closes on Escape for free. */
export function Dialog({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current
    if (el && !el.open) el.showModal?.()
  }, [])
  return (
    <dialog
      ref={ref}
      onCancel={e => { e.preventDefault(); onClose() }}
      aria-label={title}
      className="m-auto w-[min(34rem,calc(100vw-1.5rem))] max-h-[90vh] rounded-2xl p-5 bg-[var(--bg-surface)] text-[var(--text-primary)] backdrop:bg-black/50"
    >
      <div className="flex items-center justify-between gap-3 mb-4">
        <h2 className="text-xl font-semibold">{title}</h2>
        <button type="button" onClick={onClose} aria-label="Close" className="min-w-[44px] min-h-[44px] text-xl">×</button>
      </div>
      {children}
    </dialog>
  )
}
