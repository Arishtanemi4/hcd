import { useEffect, useState } from 'react'
import { getAiInsights, refreshAiInsights } from '../api/client'
import { useDashboard } from '../context/DashboardContext'
import { useToast } from '../context/ToastContext'
import PlaceholderCard from './PlaceholderCard'
import SkeletonCard from '../components/charts/SkeletonCard'

// A text card, not a chart -- 3-5 model-generated observations built from an
// already-aggregated, already-suppressed digest (see AI_SPEC.md §7). Served
// from cache so opening the dashboard never waits on the model; Refresh
// regenerates it on demand.
export default function AiInsights() {
  const { surveyId, teamId, round } = useDashboard()
  const { pushToast } = useToast()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    setData(null)
    setError(null)
    getAiInsights(surveyId, teamId, round).then(setData).catch((err) => setError(err.message))
  }, [surveyId, teamId, round])

  async function handleRefresh() {
    setRefreshing(true)
    try {
      setData(await refreshAiInsights(surveyId, teamId, round))
    } catch (err) {
      // Leave the existing (still-good) bullets on screen instead of
      // replacing them with an error state -- a failed refresh shouldn't
      // cost the user insights they already had.
      pushToast(`Could not refresh insights: ${err.message}`)
    } finally {
      setRefreshing(false)
    }
  }

  if (error) return <PlaceholderCard title="AI Insights" message="Could not load insights" />
  if (!data) return <SkeletonCard title="AI Insights" />
  if (data.configured === false) return <PlaceholderCard title="AI Insights" message="AI is not configured" />

  return (
    <div className="widget-card">
      <h3>AI Insights</h3>
      {data.error ? (
        <p className="widget-footnote">{data.error}</p>
      ) : data.bullets.length === 0 ? (
        <p className="widget-footnote">No insights yet -- click Refresh to generate some.</p>
      ) : (
        <ul className="ai-insights-list">
          {data.bullets.map((b, i) => <li key={i}>{b}</li>)}
        </ul>
      )}
      <div className="ai-insights-footer">
        {data.generated_at && (
          <span className="widget-footnote">Generated {new Date(data.generated_at).toLocaleString()}</span>
        )}
        <button className="button" onClick={handleRefresh} disabled={refreshing}>
          {refreshing ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>
    </div>
  )
}
