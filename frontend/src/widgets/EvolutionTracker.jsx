import { useDashboard } from '../context/DashboardContext'
import SpecChart from '../components/charts/SpecChart'
import { evolutionSpec } from '../specs/defaultSpecs'

// A line chart of every KPI metric across rounds, drawn through the shared
// resolver -- the single-round bar fallback and its "Collect another
// round..." message are now generic SpecChart behavior, not implemented here.
export default function EvolutionTracker() {
  const { surveyId, teamId, round, scaleAssumed, schema } = useDashboard()
  return (
    <div className="widget-card">
      <h3>Evolution</h3>
      <SpecChart bare spec={evolutionSpec(surveyId, teamId, round)} />
      <p className="widget-footnote">
        A team's size can change between rounds -- a moved line can reflect who answered, not just what changed. Check n at each point.
      </p>
      {scaleAssumed && (
        <p className="widget-footnote">
          This survey's answer scale ({schema.scale.min}–{schema.scale.max}) is an assumption, not confirmed by the source document.
        </p>
      )}
    </div>
  )
}
