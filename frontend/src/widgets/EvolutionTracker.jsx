import { useEffect, useState } from 'react'
import { Bar, Line } from 'react-chartjs-2'
import { getEvolution } from '../api/client'
import { useDashboard } from '../context/DashboardContext'
import { cssVar } from '../theme'
import PlaceholderCard from './PlaceholderCard'

const SERIES_SLOTS = ['--series-1', '--series-2', '--series-3', '--series-4', '--series-5']

// Schema labels are full sentences ("Domain Knowledge: How well you
// understand..."), fine for a KPI card's own space but unreadable crammed
// into a chart legend or axis with several series -- use just the name
// before the colon, when there is one.
function shortLabel(label) {
  return label.split(': ')[0]
}

// Line chart of each KPI metric across every round. The global round picker
// slices this down to one round client-side, which is what triggers the
// single-round bar-chart fallback -- the API always returns every round.
export default function EvolutionTracker() {
  const { surveyId, teamId, round } = useDashboard()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    setData(null)
    setError(null)
    getEvolution(surveyId, teamId).then(setData).catch((err) => setError(err.message))
  }, [surveyId, teamId])

  if (error) return <PlaceholderCard title="Evolution" message="Could not load this chart" />
  if (!data) return <PlaceholderCard title="Evolution" message="Loading…" />
  if (data.rounds.length === 0) return <PlaceholderCard title="Evolution" message="No responses yet for this scope" />

  const idx = round ? data.rounds.indexOf(round) : -1
  const rounds = idx === -1 ? data.rounds : [data.rounds[idx]]
  const seriesAtRounds = data.series.map((s) => ({
    ...s,
    values: idx === -1 ? s.values : [s.values[idx]],
    n_per_round: idx === -1 ? s.n_per_round : [s.n_per_round[idx]],
  }))

  return (
    <div className="widget-card">
      <h3>Evolution</h3>
      <div className="chart-container">
        {rounds.length <= 1 ? (
          <Bar
            data={{
              labels: seriesAtRounds.map((s) => shortLabel(s.label)),
              datasets: [{
                label: `Round ${rounds[0]}`,
                data: seriesAtRounds.map((s) => s.values[0]),
                backgroundColor: cssVar('--series-1'),
              }],
            }}
            options={{ maintainAspectRatio: false, scales: { y: { min: 0, max: 100 } } }}
          />
        ) : (
          <Line
            data={{
              labels: rounds,
              datasets: seriesAtRounds.map((s, i) => ({
                label: shortLabel(s.label),
                data: s.values,
                borderColor: cssVar(SERIES_SLOTS[i % SERIES_SLOTS.length]),
                spanGaps: false,
              })),
            }}
            options={{
              maintainAspectRatio: false,
              scales: { x: { type: 'category' }, y: { min: 0, max: 100 } },
              plugins: {
                tooltip: {
                  callbacks: {
                    label(ctx) {
                      const n = seriesAtRounds[ctx.datasetIndex].n_per_round[ctx.dataIndex]
                      return `${ctx.dataset.label}: ${ctx.formattedValue} (n = ${n})`
                    },
                  },
                },
              },
            }}
          />
        )}
      </div>
      {rounds.length <= 1 && <p className="widget-footnote">Collect another round to see trends.</p>}
    </div>
  )
}
