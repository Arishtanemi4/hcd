import { useEffect, useState } from 'react'
import { Radar, Doughnut } from 'react-chartjs-2'
import { getDisc, getMe } from '../api/client'
import { useDashboard } from '../context/DashboardContext'
import { cssVar, hexToRgba } from '../theme'
import PlaceholderCard from './PlaceholderCard'

const DIMENSIONS = ['D', 'I', 'S', 'C']

// DISC radar (team mean + "you") plus a shares doughnut, for s1 only. s2
// carries no DISC items, so it's survey-gated to a placeholder instead.
export default function DiscProfile() {
  const { surveyId, teamId, round } = useDashboard()
  const [disc, setDisc] = useState(null)
  const [discError, setDiscError] = useState(null)
  const [me, setMe] = useState(null)

  useEffect(() => {
    setDisc(null)
    setDiscError(null)
    getDisc(surveyId, teamId, round).then(setDisc).catch((err) => setDiscError(err.message))
  }, [surveyId, teamId, round])

  useEffect(() => {
    setMe(null)
    getMe(surveyId).then(setMe).catch(() => setMe(null))
  }, [surveyId])

  if (discError) return <PlaceholderCard title="DISC Profile" message="Could not load this chart" />
  if (!disc) return <PlaceholderCard title="DISC Profile" message="Loading…" />
  if (disc.available === false) return <PlaceholderCard title="DISC Profile" message={disc.reason} />
  if (disc.suppressed) return <PlaceholderCard title="DISC Profile" message={disc.reason} icon="lock" />

  const datasets = [
    {
      label: 'Team mean',
      data: DIMENSIONS.map((d) => disc.dimensions[d]),
      borderColor: cssVar('--series-2'),
      backgroundColor: hexToRgba(cssVar('--series-2'), 0.2),
    },
  ]
  if (me && me.dimensions) {
    datasets.unshift({
      label: 'You',
      data: DIMENSIONS.map((d) => me.dimensions[d]),
      borderColor: cssVar('--series-1'),
      backgroundColor: hexToRgba(cssVar('--series-1'), 0.2),
    })
  }

  const shareColors = [cssVar('--series-1'), cssVar('--series-2'), cssVar('--series-3'), cssVar('--series-4')]

  return (
    <div className="widget-card">
      <h3>DISC Profile</h3>
      <div className="disc-layout">
        <div className="chart-container">
          <Radar
            data={{ labels: DIMENSIONS, datasets }}
            options={{
              maintainAspectRatio: false,
              scales: { r: { min: 0, max: 100, ticks: { stepSize: 25 } } },
            }}
          />
        </div>
        <div className="chart-container">
          <Doughnut
            data={{
              labels: DIMENSIONS,
              datasets: [{ data: DIMENSIONS.map((d) => disc.shares[d]), backgroundColor: shareColors }],
            }}
            options={{ maintainAspectRatio: false }}
          />
        </div>
      </div>
      <p>Primary style: {disc.primary_style}</p>
      <p className="disc-caveat">{disc.caveat}</p>
      <div className="widget-footnote">n = {disc.n}</div>
    </div>
  )
}
