import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Dialog } from '../components/Dialog'
import { Field } from '../components/Field'
import { navigate } from '../navigation'
import { cents } from '../presentation'

import { filterLabels } from './filter-fields'
import type { Filter } from './filter-fields'
export function Filters({ search, categories, onClose }: { search: string; categories: string[]; onClose: () => void }) {
  const [values, setValues] = useState(() => Object.fromEntries(Object.keys(filterLabels).map(key => [key, new URLSearchParams(search).get(key) ?? ''])) as Record<Filter, string>)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const first = useRef<HTMLInputElement>(null)
  useEffect(() => { const invalid = Object.keys(errors)[0]; if (invalid) document.getElementById(`filter-${invalid}`)?.focus() }, [errors])
  function submit(event: FormEvent) {
    event.preventDefault()
    const invalid: Record<string, string> = {}
    if (values.date_from && values.date_to && values.date_from > values.date_to) invalid.date_to = 'To date must be on or after the from date.'
    for (const name of ['price_min', 'price_max'] as const) {
      if (!values[name]) continue
      try { if (cents(values[name]) > 9999999999n) invalid[name] = 'Use a price from 0 to 99,999,999.99.' }
      catch { invalid[name] = 'Use a nonnegative price with at most two decimal places.' }
    }
    if (!invalid.price_min && !invalid.price_max && values.price_min && values.price_max && cents(values.price_min) > cents(values.price_max)) invalid.price_max = 'Maximum price must be at least the minimum.'
    setErrors(invalid)
    if (Object.keys(invalid).length) return
    const query = new URLSearchParams()
    for (const name of Object.keys(filterLabels) as Filter[]) if (values[name].trim()) query.set(name, values[name].trim())
    onClose(); navigate('/events' + (query.size ? `?${query}` : ''))
  }
  return <Dialog title="Find your kind of evening" onClose={onClose}>
    <p className="muted">A place, a date, a particular mood. All filters work together. Date ranges cover whole days in India Standard Time.</p>
    <form onSubmit={submit} noValidate>
      <div className="filter-grid">
        {(Object.keys(filterLabels) as Filter[]).map((name, index) => <Field key={name} id={`filter-${name}`} ref={index === 0 ? first : undefined} data-autofocus={index === 0 ? true : undefined} label={filterLabels[name]} type={name.startsWith('date') ? 'date' : 'text'} inputMode={name.startsWith('price') ? 'decimal' : undefined} list={name === 'category' ? 'known-categories' : undefined} value={values[name]} onChange={event => setValues({ ...values, [name]: event.target.value })} error={errors[name]} />)}
      </div>
      <datalist id="known-categories">{categories.map(category => <option key={category} value={category} />)}</datalist>
      <div className="dialog-actions"><button className="button" type="submit">Apply filters</button><button className="text-button" type="button" onClick={() => { onClose(); navigate('/events') }}>Clear filters</button></div>
    </form>
  </Dialog>
}
