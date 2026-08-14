import { useDashboard } from '../context/DashboardContext'
import { useToast } from '../context/ToastContext'
import SpecChart from '../components/charts/SpecChart'

// Every chart the current user has saved to this survey, each still drawn
// through the same SpecChart path as the default widgets, with a delete
// button per chart.
export default function MyCharts() {
  const { charts, removeChart } = useDashboard()
  const { pushToast } = useToast()

  if (charts.length === 0) {
    return <p>No saved charts yet. Ask for one in the right sidebar and click "Add to dashboard".</p>
  }

  async function handleDelete(chartId) {
    try {
      await removeChart(chartId)
    } catch (err) {
      pushToast(`Could not delete chart: ${err.message}`)
    }
  }

  return (
    <div className="overview-grid">
      {charts.map((c) => (
        <div key={c.chart_id} className="grid-extra my-chart-item">
          <SpecChart spec={c.spec} />
          <button className="button" onClick={() => handleDelete(c.chart_id)}>Delete</button>
        </div>
      ))}
    </div>
  )
}
