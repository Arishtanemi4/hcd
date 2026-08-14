import { useEffect, useState } from 'react'
import TopNav from './TopNav'
import LeftSidebar from './LeftSidebar'
import RightSidebar from './RightSidebar'
import KpiCards from '../widgets/KpiCards'
import DiscProfile from '../widgets/DiscProfile'
import EvolutionTracker from '../widgets/EvolutionTracker'
import DisparityCheck from '../widgets/DisparityCheck'
import AiInsights from '../widgets/AiInsights'
import SpecChart from '../components/charts/SpecChart'
import ToastStack from '../components/ToastStack'
import { useDashboard } from '../context/DashboardContext'

// The three-panel shell every page renders inside. The center panel defaults
// to the Overview page's five widget slots (FRONTEND_SPEC.md §1) plus any
// AI-generated charts saved to this page; passing children swaps in a
// different page (Survey, Admin, My Charts) without changing the shell.
export default function MainLayout({ health, healthError, page = 'overview', children }) {
  const { setPage, charts } = useDashboard()
  useEffect(() => { setPage(page) }, [page, setPage])

  // Both sidebars' presentation state lives here, not in DashboardContext --
  // it's UI chrome (collapsed/open), not dashboard-scope data. Left starts
  // expanded; right starts closed since it's only a slide-over below 1200px
  // (harmless above that width, where CSS ignores this state entirely).
  const [leftCollapsed, setLeftCollapsed] = useState(false)
  const [rightOpen, setRightOpen] = useState(false)

  return (
    <div className="app-shell">
      <TopNav health={health} healthError={healthError} />
      <div className="app-body">
        <LeftSidebar collapsed={leftCollapsed} onToggle={() => setLeftCollapsed((v) => !v)} />
        <main className="center-panel">
          {children ?? (
            <div className="overview-grid">
              <div className="grid-kpis"><KpiCards /></div>
              <div className="grid-disc"><DiscProfile /></div>
              <div className="grid-evolution"><EvolutionTracker /></div>
              <div className="grid-disparity"><DisparityCheck /></div>
              <div className="grid-ai"><AiInsights /></div>
              {charts.map((c) => (
                <div key={c.chart_id} className="grid-extra"><SpecChart spec={c.spec} /></div>
              ))}
            </div>
          )}
        </main>
        {rightOpen && <div className="right-sidebar-backdrop" onClick={() => setRightOpen(false)} />}
        <button
          type="button"
          className="right-sidebar-toggle"
          onClick={() => setRightOpen(true)}
          aria-label="Open chart assistant"
        >
          💬
        </button>
        <RightSidebar health={health} open={rightOpen} onClose={() => setRightOpen(false)} />
      </div>
      <ToastStack />
    </div>
  )
}
