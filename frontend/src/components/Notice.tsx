import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'
export function Notice({ children, focus = false, kind = 'error' }: { children: ReactNode; focus?: boolean; kind?: 'error' | 'success' }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { if (focus) ref.current?.focus() }, [children, focus])
  return <div ref={ref} tabIndex={-1} className={`notice notice-${kind}`} role={kind === 'error' ? 'alert' : 'status'}>{children}</div>
}
