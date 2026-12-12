import { useState } from 'react'
import type { FormEvent } from 'react'
import { Notice } from '../components/Notice'
import { useNow } from '../hooks/useNow'
import { useResource } from '../hooks/useResource'
import { navigate } from '../navigation'
import { EventCard } from './EventCard'
import { Filters } from './Filters'
import { filterLabels } from './filter-fields'
import { decodeEvents } from './types'

function QuickSearch({ search }: { search: string }) {
  const [name, setName] = useState(new URLSearchParams(search).get('name') ?? '')
  function submit(event: FormEvent) {
    event.preventDefault()
    const query = new URLSearchParams(search)
    if (name.trim()) query.set('name', name.trim()); else query.delete('name')
    navigate('/events' + (query.size ? `?${query}` : ''))
  }
  return <form className="quick-search" role="search" onSubmit={submit}><label className="sr-only" htmlFor="quick-name">Search event names</label><input id="quick-name" placeholder="Find an evening worth making time for…" value={name} onChange={event => setName(event.target.value)} maxLength={160} /><button className="button button-secondary" type="submit">Find</button></form>
}

export function ExplorePage({ search }: { search: string }) {
  const resource = useResource(search ? `/api/events/search${search}` : '/api/events', decodeEvents)
  const [filters, setFilters] = useState(false)
  const now = useNow()
  const events = resource.data ?? []
  const query = new URLSearchParams(search)
  const categories = [...new Set(events.map(event => event.category))]
  function remove(key: string) { query.delete(key); navigate('/events' + (query.size ? `?${query}` : '')) }
  return <section className="explore-page" aria-busy={resource.loading}>
    <div className="page-intro"><div><p className="eyebrow">The Evently programme</p><h1>Less scrolling.<br /><em>More being there.</em></h1></div><p className="intro-note">For the nights you remember.<br />And the people you meet along the way.</p></div>
    <div className="search-toolbar"><QuickSearch key={search} search={search} /><button className="button button-secondary filter-trigger" type="button" onClick={() => setFilters(true)}>All filters <span aria-hidden="true">☷</span></button></div>
    {search && <div className="applied-filters" aria-label="Applied filters">{[...query].map(([key, value]) => <button className="filter-chip" key={key} onClick={() => remove(key)} aria-label={`Remove ${filterLabels[key as keyof typeof filterLabels] ?? key}: ${value}`}>{filterLabels[key as keyof typeof filterLabels] ?? key}: {value} <span aria-hidden="true">×</span></button>)}<button className="text-button" onClick={() => navigate('/events')}>Clear filters</button></div>}
    {resource.loading && <div className="programme-loading"><p role="status">Loading the programme…</p><div className="skeleton" aria-hidden="true" /></div>}
    {resource.error && <Notice><p>{resource.error.message}</p><button className="button button-secondary" onClick={resource.reload}>Try again</button></Notice>}
    {!resource.loading && !resource.error && events.length === 0 && <div className="empty-state"><p className="eyebrow">Room for a new plan</p><h2>{search ? 'No evenings match just yet.' : 'A little quiet, for now.'}</h2><p>{search ? 'Try a different date, venue or price. The next good plan might be a little outside your usual.' : 'There are no upcoming events in the programme. Come back for the next chapter.'}</p></div>}
    {!!events.length && <><div className="section-rule"><h2>{search ? 'Your discoveries' : 'Coming up'}</h2><span aria-live="polite">{events.length} upcoming {events.length === 1 ? 'event' : 'events'}</span></div><EventCard event={events[0]!} featured index={0} now={now} /><div className="programme-list">{events.slice(1).map((event, index) => <EventCard key={event.id} event={event} index={index + 1} now={now} />)}</div></>}
    {filters && <Filters search={search} categories={categories} onClose={() => setFilters(false)} />}
  </section>
}
