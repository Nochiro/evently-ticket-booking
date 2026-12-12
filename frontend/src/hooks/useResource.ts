import { useEffect, useState } from 'react'
import { ApiError } from '../api'
import type { Decoder } from '../api'
import { useAuth } from '../auth/context'

interface Result<T> { key: string; path: string; data: T | null; error: ApiError | null }
export function useResource<T>(path: string, decode: Decoder<T>) {
  const { api } = useAuth()
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<Result<T>>({ key: '', path: '', data: null, error: null })
  const key = `${path}\n${revision}`
  useEffect(() => {
    let active = true
    const controller = new AbortController()
    void api(path, decode, { signal: controller.signal }).then(data => {
      if (active) setResult({ key, path, data, error: null })
    }).catch(error => {
      if (active) setResult(previous => ({ key, path, data: previous.path === path ? previous.data : null,
        error: error instanceof ApiError ? error : new ApiError(0, 'NETWORK_ERROR', 'We could not load this page. Please try again.') }))
    })
    return () => { active = false; controller.abort() }
  }, [api, path, key, decode])
  return { data: result.path === path ? result.data : null, error: result.key === key ? result.error : null,
    loading: result.key !== key, reload: () => setRevision(value => value + 1) }
}
