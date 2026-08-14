import { useEffect, useState } from 'react'
import { resolveChart } from '../api/client'

// Fetches the {labels, datasets, meta} data for one ChartSpec. Stringifying
// the spec gives useEffect a stable dependency, since callers rebuild a
// fresh spec object on every render.
export function useResolve(spec) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const key = JSON.stringify(spec)

  useEffect(() => {
    setData(null)
    setError(null)
    resolveChart(spec).then(setData).catch((err) => setError(err.message))
    // key already captures every field of spec that matters here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])

  return { data, error, loading: !data && !error }
}
