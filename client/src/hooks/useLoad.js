import { useCallback, useEffect, useState } from 'react'
import { request } from '../api/client.js'

/** Učitava GET rutu. `data` je null dok traje učitavanje. */
export function useLoad(path) {
  const [state, setState] = useState({ path: null, data: null, error: null })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    request('GET', path)
      .then((data) => active && setState({ path, data, error: null }))
      .catch((error) => active && setState({ path, data: null, error }))
    // Zakasneo odgovor za prethodnu putanju se odbacuje.
    return () => {
      active = false
    }
  }, [path, attempt])

  const reload = useCallback(() => setAttempt((value) => value + 1), [])
  const setData = useCallback((data) => setState((current) => ({ ...current, data })), [])
  const current = state.path === path
  return {
    data: current ? state.data : null,
    error: current ? state.error : null,
    reload,
    setData,
  }
}
