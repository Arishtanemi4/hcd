import TopNav from './TopNav'
import LeftSidebar from './LeftSidebar'
import RightSidebar from './RightSidebar'
import KpiCards from '../widgets/KpiCards'
import DiscProfile from '../widgets/DiscProfile'
import EvolutionTracker from '../widgets/EvolutionTracker'
import DisparityCheck from '../widgets/DisparityCheck'
import AiInsightsPlaceholder from '../widgets/AiInsightsPlaceholder'

// The three-panel shell every page renders inside. The center panel defaults
// to the Overview page's five widget slots (FRONTEND_SPEC.md §1); passing
// children swaps in a different page (Survey, Admin) without changing the
// shell around it.
export default function MainLayout({ health, healthError, children }) {
  return (
    <div className="app-shell">
      <TopNav health={health} healthError={healthError} />
      <div className="app-body">
        <LeftSidebar />
        <main className="center-panel">
          {children ?? (
            <div className="overview-grid">
              <div className="grid-kpis"><KpiCards /></div>
              <div className="grid-disc"><DiscProfile /></div>
              <div className="grid-evolution"><EvolutionTracker /></div>
              <div className="grid-disparity"><DisparityCheck /></div>
              <div className="grid-ai"><AiInsightsPlaceholder /></div>
            </div>
          )}
        </main>
        <RightSidebar />
      </div>
    </div>
  )
}
