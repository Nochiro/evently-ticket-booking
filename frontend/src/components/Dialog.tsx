import { useEffect, useId, useRef } from 'react'
import type { ReactNode } from 'react'

export function Dialog({ title, children, onClose, busy = false }: { title: string; children: ReactNode; onClose: () => void; busy?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const close = useRef(onClose)
  useEffect(() => { close.current = onClose }, [onClose])
  useEffect(() => {
    const previous = document.activeElement
    const dialog = ref.current!
    dialog.showModal()
    dialog.querySelector<HTMLElement>('[data-autofocus]')?.focus()
    return () => { if (dialog.open) dialog.close(); if (previous instanceof HTMLElement && previous.isConnected) previous.focus() }
  }, [])
  return <dialog ref={ref} aria-labelledby={titleId} aria-busy={busy} className="dialog" onCancel={event => { event.preventDefault(); if (!busy) close.current() }} onKeyDown={event => {
    if (event.key === 'Escape') { event.preventDefault(); if (!busy) close.current(); return }
    if (event.key !== 'Tab') return
    const stops = [...event.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),[tabindex="0"]')]
    const first = stops[0], last = stops.at(-1)
    if (!first) { event.preventDefault(); return }
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
  }}>
    <header className="dialog-header"><h2 id={titleId}>{title}</h2><button type="button" className="text-button" disabled={busy} aria-label={`Close ${title}`} onClick={onClose}>Close ×</button></header>
    {children}
  </dialog>
}
