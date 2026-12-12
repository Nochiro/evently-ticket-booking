import type { InputHTMLAttributes, Ref } from 'react'
export function Field({ label, error, hint, id, ref, ...props }: InputHTMLAttributes<HTMLInputElement> & { id: string; label: string; error?: string | undefined; hint?: string | undefined; ref?: Ref<HTMLInputElement> | undefined }) {
  return <div className="field"><label htmlFor={id}>{label}</label>{hint && <p id={`${id}-hint`} className="field-hint">{hint}</p>}<input {...props} id={id} ref={ref} aria-invalid={error ? true : undefined} aria-describedby={[hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined} />{error && <p id={`${id}-error`} className="field-error">{error}</p>}</div>
}
