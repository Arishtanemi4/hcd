import { createContext, useContext, useState } from 'react'

// Global filter state every widget reads from -- survey, team, and round.
// rounds is hardcoded to match the synthetic generator's fixed ROUNDS list;
// a real GET /api/surveys (Phase 4) will replace this with live data.
const DashboardContext = createContext(null)

const TEAMS = [
  { team_id: 'team-a', label: 'Team A' },
  { team_id: 'team-b', label: 'Team B' },
  { team_id: 'team-c', label: 'Team C' },
  { team_id: 'team-d', label: 'Team D' },
]
const ROUNDS = [1, 2, 3]

export function DashboardProvider({ children }) {
  const [surveyId, setSurveyId] = useState('s1')
  const [teamId, setTeamId] = useState('') // '' = all teams
  const [round, setRound] = useState(null) // null = latest

  return (
    <DashboardContext.Provider value={{ surveyId, setSurveyId, teamId, setTeamId, round, setRound, teams: TEAMS, rounds: ROUNDS }}>
      {children}
    </DashboardContext.Provider>
  )
}

export function useDashboard() {
  return useContext(DashboardContext)
}
