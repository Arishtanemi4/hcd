import KpiCards from '../widgets/KpiCards'
import EvolutionTracker from '../widgets/EvolutionTracker'

// Standalone, larger version of the KPI cards + evolution tracker slice of
// the Overview grid. Same widgets, same data -- no new backend surface.
export default function TeamHealth() {
  return (
    <div className="team-health-page">
      <KpiCards />
      <EvolutionTracker />
    </div>
  )
}
