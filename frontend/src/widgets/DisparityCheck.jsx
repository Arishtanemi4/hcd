import { useEffect, useState } from 'react'
import { useDashboard } from '../context/DashboardContext'
import SpecChart from '../components/charts/SpecChart'
import SkeletonCard from '../components/charts/SkeletonCard'
import { disparitySpec, KPI_KEYS } from '../specs/defaultSpecs'

// Horizontal bar comparing every team on one metric at a time. The bars
// themselves render through the shared SpecChart path (including the dashed
// mean reference line, which SpecChart draws for any team-grouped
// single-metric chart); this widget only owns the metric dropdown and the
// spread/flag/caption text below the chart, read back from the resolved meta.
export default function DisparityCheck() {
  const { surveyId, round, schema, scaleAssumed } = useDashboard()
  const [metric, setMetric] = useState('')
  const [resolved, setResolved] = useState(null)

  // Options come from the schema, not a scope-filtered aggregate endpoint --
  // a team_member whose own team is suppressed (n < MIN_N) would otherwise
  // never get a successful GET /api/metrics/kpis and the dropdown would be
  // stuck loading forever. The schema has no scope at all.
  const allItems = schema?.sections?.flatMap((s) => s.items) ?? []
  const options = KPI_KEYS[surveyId]
    .map((key) => allItems.find((i) => i.key === key))
    .filter(Boolean)
    .map((item) => ({ key: item.key, label: item.label }))

  useEffect(() => {
    setMetric('')
  }, [surveyId])

  useEffect(() => {
    if (!metric && options.length > 0) setMetric(options[0].key)
    // options is derived fresh every render from schema/surveyId; only react to those two actually changing.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [schema, surveyId])

  useEffect(() => {
    setResolved(null)
  }, [surveyId, metric, round])

  if (!metric) return <SkeletonCard title="Inter-Team Disparity" />

  return (
    <div className="widget-card">
      <h3>Inter-Team Disparity</h3>
      <select value={metric} onChange={(e) => setMetric(e.target.value)}>
        {options.map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
      </select>

      <SpecChart bare spec={disparitySpec(surveyId, metric, round)} onData={setResolved} />

      {resolved && !resolved.meta.suppressed && !resolved.meta.empty_reason && (
        <>
          <p>
            Spread: {resolved.meta.spread} pts {resolved.meta.flagged && <span className="disparity-flag">⚠ flagged</span>}
          </p>
          <p>{resolved.meta.caption}</p>
          {resolved.meta.suppressed_teams > 0 && (
            <p className="widget-footnote">{resolved.meta.suppressed_teams} teams hidden — too few responses.</p>
          )}
        </>
      )}
      {scaleAssumed && (
        <p className="widget-footnote">
          This survey's answer scale ({schema.scale.min}–{schema.scale.max}) is an assumption, not confirmed by the source document.
        </p>
      )}
    </div>
  )
}
