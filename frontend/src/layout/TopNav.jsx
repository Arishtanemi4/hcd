import { Link } from 'react-router-dom'
import { useDashboard } from '../context/DashboardContext'
import { useAuth } from '../context/AuthContext'

// The top bar: brand, the survey/round/team filter pickers, the account
// area, and the backend health badge.
export default function TopNav({ health, healthError }) {
  const { surveyId, setSurveyId, teamId, setTeamId, round, setRound, teams, rounds } = useDashboard()
  const { user, logout } = useAuth()
  const canSeeAllTeams = user.role === 'stakeholder' || user.role === 'super_user'
  const ownTeamLabel = user.team_id
    ? (teams.find((t) => t.team_id === user.team_id)?.name ?? user.team_id)
    : 'No team yet'

  return (
    <header className="top-nav">
      <span className="top-nav-brand">HCD</span>
      <div className="top-nav-filters">
        <select value={surveyId} onChange={(e) => setSurveyId(e.target.value)}>
          <option value="s1">Survey 1</option>
          <option value="s2">Survey 2</option>
        </select>
        <select value={round ?? ''} onChange={(e) => setRound(e.target.value ? Number(e.target.value) : null)}>
          <option value="">Latest</option>
          {rounds.map((r) => <option key={r} value={r}>Round {r}</option>)}
        </select>
        {/* Team picker is presentation only, per FRONTEND_SPEC.md's TopNav
            row -- a team_member sees their own team as a static label. */}
        {canSeeAllTeams ? (
          <select value={teamId} onChange={(e) => setTeamId(e.target.value)}>
            <option value="">All teams</option>
            {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.name}</option>)}
          </select>
        ) : (
          <span className="top-nav-own-team">{ownTeamLabel}</span>
        )}
      </div>
      <div className="top-nav-account">
        {healthError && (
          <span className="health-badge health-bad">API unreachable: {healthError}</span>
        )}
        {health && (
          <span className="health-badge health-ok">
            API: {health.status} · surveys: {health.surveys.length}
          </span>
        )}
        <span>{user.name}</span>
        <Link to="/profile" className="top-nav-profile">Profile</Link>
        <span onClick={logout} className="top-nav-logout">Logout</span>
      </div>
    </header>
  )
}
