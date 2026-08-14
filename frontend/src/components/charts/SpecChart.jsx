import { useEffect } from 'react'
import { useResolve } from '../../hooks/useResolve'
import PlaceholderCard from '../../widgets/PlaceholderCard'
import { chartRegistry } from './chartRegistry'
import { chartDataFor, optionsFor } from './optionsFor'
import { makeReferenceLinePlugin } from './referenceLinePlugin'
import SkeletonCard from './SkeletonCard'
import NoticeCard from './NoticeCard'
import ChartErrorBoundary from './ErrorBoundary'

// Mirrors backend/config.py's MAX_SERIES -- a small, presentation-only
// duplicate, the same pattern the frontend's defaultSpecs.js already uses
// for KPI_KEYS.
const MAX_SERIES = 12

// The single rendering path for every chart in the app -- the checked-in
// default widgets and every AI-generated chart alike. Fetches a spec's data
// and draws it, handling all four states the backend can return: loading,
// error, suppressed, and empty. `bare` skips this component's own heading
// for a parent widget that supplies its own; `onData` lets a parent read the
// resolved meta (e.g. Disparity's spread/flag) without a second fetch.
export default function SpecChart({ spec, bare = false, onData }) {
  const { data, error, loading } = useResolve(spec)

  useEffect(() => {
    if (data) onData?.(data)
    // onData is expected to be a stable callback; only re-fire when the data itself changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data])

  if (loading) return <SkeletonCard title={spec.title} />
  if (error) return <PlaceholderCard title={spec.title} message="Could not load this chart" />
  if (data.meta.suppressed) return <NoticeCard title={spec.title} message={data.meta.reason} icon="lock" />
  if (data.meta.empty_reason) return <NoticeCard title={spec.title} message={data.meta.empty_reason} />

  // A single round can't draw a line -- fall back to a bar of that one point.
  const fellBack = spec.type === 'line' && data.labels.length <= 1
  const effectiveSpec = fellBack ? { ...spec, type: 'bar' } : spec
  const Chart = chartRegistry[effectiveSpec.type]
  // A dashed mean line applies to any team-grouped single-metric bar, not
  // just the checked-in Disparity widget -- an AI-generated chart shaped the
  // same way gets it for free.
  const extraPlugins = effectiveSpec.type === 'bar' && data.meta.overall_mean != null
    ? [makeReferenceLinePlugin(data.meta.overall_mean)]
    : []

  const body = (
    <ChartErrorBoundary fallback={<PlaceholderCard title={spec.title} />}>
      {effectiveSpec.type === 'kpi' ? (
        <Chart data={data} />
      ) : (
        <div className="chart-container">
          <Chart data={chartDataFor(effectiveSpec, data)} options={optionsFor(effectiveSpec, data)} plugins={extraPlugins} />
        </div>
      )}
      {data.meta.truncated && <p className="widget-footnote">Showing the first {MAX_SERIES} series.</p>}
      {fellBack && <p className="widget-footnote">Collect another round to see trends.</p>}
      {effectiveSpec.type !== 'kpi' && <p className="widget-footnote">n = {data.meta.n}</p>}
    </ChartErrorBoundary>
  )

  if (bare || effectiveSpec.type === 'kpi') return body
  return (
    <div className="widget-card">
      <h3>{spec.title}</h3>
      {body}
    </div>
  )
}
