import { useEffect, useState } from 'react'
import { Bar } from 'react-chartjs-2'
import { getDisparity, getKpis } from '../api/client'
import { useDashboard } from '../context/DashboardContext'
import { cssVar } from '../theme'
import PlaceholderCard from './PlaceholderCard'
import { makeReferenceLinePlugin } from './referenceLinePlugin'

// Horizontal bar comparing every team on one metric at a time, with a
// reference line at the overall mean and the spread/flag called out below
// the chart -- the spread number is the point of this widget, not the bars.
export default function DisparityCheck() {
  const { surveyId, round } = useDashboard()
  const [options, setOptions] = useState([])
  const [metric, setMetric] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    setOptions([])
    setMetric('')
    getKpis(surveyId).then((kpis) => {
      const opts = kpis.metrics.map((m) => ({ key: m.key, label: m.label }))
      setOptions(opts)
      if (opts.length > 0) setMetric(opts[0].key)
    }).catch(() => setOptions([]))
  }, [surveyId])

  useEffect(() => {
    if (!metric) return
    setData(null)
    setError(null)
    getDisparity(surveyId, metric, round).then(setData).catch((err) => setError(err.message))
  }, [surveyId, metric, round])

  if (error) return <PlaceholderCard title="Inter-Team Disparity" message="Could not load this chart" />
  if (!data) return <PlaceholderCard title="Inter-Team Disparity" message="Loading…" />

  return (
    <div className="widget-card">
      <h3>Inter-Team Disparity</h3>
      <select value={metric} onChange={(e) => setMetric(e.target.value)}>
        {options.map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
      </select>

      {data.teams.length === 0 ? (
        <PlaceholderCard message="Not enough responses to display this anonymously." icon="lock" />
      ) : (
        <div className="chart-container">
          <Bar
            data={{
              labels: data.teams.map((t) => t.label),
              datasets: [{
                data: data.teams.map((t) => t.value),
                backgroundColor: cssVar('--series-1'),
              }],
            }}
            options={{
              indexAxis: 'y',
              maintainAspectRatio: false,
              scales: { x: { min: 0, max: 100 } },
              plugins: { legend: { display: false } },
            }}
            plugins={[makeReferenceLinePlugin(data.overall_mean)]}
          />
        </div>
      )}

      <p>
        Spread: {data.spread} pts {data.flagged && <span className="disparity-flag">⚠ flagged</span>}
      </p>
      <p>{data.caption}</p>
      {data.suppressed_teams > 0 && (
        <p className="widget-footnote">{data.suppressed_teams} teams hidden — too few responses.</p>
      )}
    </div>
  )
}
