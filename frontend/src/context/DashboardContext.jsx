import { createContext, useContext, useEffect, useState } from 'react'
import { deleteChart, getSurveySchema, getTeams, listCharts, reorderCharts as apiReorderCharts } from '../api/client'

// Global filter state every widget reads from -- survey, team, and round.
// rounds is hardcoded to match the synthetic generator's fixed ROUNDS list;
// a real GET /api/surveys (Phase 4) will replace this with live data.
const DashboardContext = createContext(null)

const ROUNDS = [1, 2, 3]

export function DashboardProvider({ children }) {
  const [surveyId, setSurveyId] = useState('s1')
  const [teamId, setTeamId] = useState('') // '' = all teams
  const [round, setRound] = useState(null) // null = latest
  const [page, setPage] = useState('overview') // which left-sidebar page is active, set by MainLayout
  const [charts, setCharts] = useState([]) // saved charts for the current survey + page
  const [schema, setSchema] = useState(null) // the current survey's schema -- scale.assumed, item labels, etc.
  const [teams, setTeams] = useState([]) // every team that exists, {team_id, name, ...}[] -- Phase 8, replaces a hardcoded const

  useEffect(() => {
    listCharts(surveyId, page).then(setCharts).catch(() => setCharts([]))
  }, [surveyId, page])

  // Fetched once on mount, not per survey -- teams aren't survey-scoped.
  // Refetched after a create/join on /profile via refreshTeams(), same
  // reasoning as AuthContext.updateTeam() re-setting user in place.
  useEffect(() => {
    getTeams().then(setTeams).catch(() => setTeams([]))
  }, [])

  function refreshTeams() {
    return getTeams().then(setTeams).catch(() => setTeams([]))
  }

  // Fetched once per survey switch, not per widget -- feeds both the
  // scale-assumption footnote (every numeric widget) and DisparityCheck's
  // metric dropdown, so neither has to fetch it separately.
  useEffect(() => {
    setSchema(null)
    getSurveySchema(surveyId).then(setSchema).catch(() => setSchema(null))
  }, [surveyId])

  const scaleAssumed = schema?.scale?.assumed === true

  // The save response already carries a real chart_id, so an optimistic
  // append needs no refetch.
  function addChart(chart) {
    setCharts((prev) => [...prev, chart])
  }

  async function removeChart(chartId) {
    await deleteChart(chartId)
    setCharts((prev) => prev.filter((c) => c.chart_id !== chartId))
  }

  // Optimistic reorder: resort local state immediately so a drag feels
  // instant, then confirm with the server; roll back on failure.
  async function reorderCharts(chartIds) {
    const order = new Map(chartIds.map((id, i) => [id, i]))
    const previous = charts
    setCharts((prev) => [...prev].sort((a, b) => order.get(a.chart_id) - order.get(b.chart_id)))
    try {
      await apiReorderCharts({ survey_id: surveyId, page, chart_ids: chartIds })
    } catch (err) {
      setCharts(previous)
      throw err
    }
  }

  return (
    <DashboardContext.Provider value={{
      surveyId, setSurveyId, teamId, setTeamId, round, setRound, teams, refreshTeams, rounds: ROUNDS,
      page, setPage, charts, addChart, removeChart, reorderCharts, schema, scaleAssumed,
    }}>
      {children}
    </DashboardContext.Provider>
  )
}

export function useDashboard() {
  return useContext(DashboardContext)
}
