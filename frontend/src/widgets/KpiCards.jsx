import { useDashboard } from '../context/DashboardContext'
import SpecChart from '../components/charts/SpecChart'
import { kpiSpecs } from '../specs/defaultSpecs'

// Five independent SpecChart calls, one per KPI metric -- keeps this widget
// on the same single rendering path as every other chart in the app, and
// means one broken metric doesn't blank the whole row.
export default function KpiCards() {
  const { surveyId, teamId, round, scaleAssumed, schema } = useDashboard()
  return (
    <div>
      <div className="kpi-cards">
        {kpiSpecs(surveyId, teamId, round).map((spec) => (
          <SpecChart key={spec.metrics[0]} spec={spec} />
        ))}
      </div>
      <p className="widget-footnote">
        A delta vs. the previous round can also reflect who answered, not just what changed — check n before reading it as a trend.
      </p>
      {scaleAssumed && (
        <p className="widget-footnote">
          This survey's answer scale ({schema.scale.min}–{schema.scale.max}) is an assumption, not confirmed by the source document.
        </p>
      )}
    </div>
  )
}
