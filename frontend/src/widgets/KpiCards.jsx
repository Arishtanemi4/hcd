import { useEffect, useState } from 'react'
import { getKpis } from '../api/client'
import { useDashboard } from '../context/DashboardContext'
import PlaceholderCard from './PlaceholderCard'

// Fetches the current survey/team/round's KPI set and renders one card per metric.
export default function KpiCards() {
  const { surveyId, teamId, round } = useDashboard()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    setData(null)
    setError(null)
    getKpis(surveyId, teamId, round).then(setData).catch((err) => setError(err.message))
  }, [surveyId, teamId, round])

  if (error) return <PlaceholderCard title="KPIs" message="Could not load this chart" />
  if (!data) return <PlaceholderCard title="KPIs" message="Loading…" />
  if (data.suppressed) return <PlaceholderCard title="KPIs" message={data.reason} icon="lock" />

  return (
    <div className="kpi-cards">
      {data.metrics.map((m) => (
        <KpiCard key={m.key} metric={m} />
      ))}
    </div>
  )
}

function KpiCard({ metric }) {
  const { label, value, n, delta_vs_previous_round: delta, direction } = metric
  // Colour by direction, never by the sign of the delta -- cognitive load
  // rising is bad (critical red) even though the number went up.
  const good = delta == null ? null : (direction === 'higher_is_better') === (delta > 0)
  const deltaColor = delta == null ? 'var(--color-ink-muted)' : good ? 'var(--status-good)' : 'var(--status-critical)'

  return (
    <div className="kpi-card">
      <div className="kpi-card-label">{label}</div>
      <div className="kpi-card-value">{value == null ? '—' : Math.round(value)}</div>
      <div className="kpi-card-delta" style={{ color: deltaColor }}>
        {delta == null ? '—' : `${delta > 0 ? '▲' : '▼'} ${Math.abs(delta).toFixed(1)} vs previous round`}
      </div>
      <div className="kpi-card-n">n = {n}</div>
    </div>
  )
}
