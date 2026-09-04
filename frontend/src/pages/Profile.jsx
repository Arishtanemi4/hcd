import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { useDashboard } from '../context/DashboardContext'
import { createTeam } from '../api/client'

// Identity display for every role, plus (team_member only) the join/create/
// switch-team flow. stakeholder/super_user see identity only -- PATCH
// /auth/me/team 403s for both, so there's nothing else this page offers them.
export default function Profile() {
  const { user, updateTeam } = useAuth()
  const { teams, refreshTeams } = useDashboard()
  const [selectedTeamId, setSelectedTeamId] = useState('')
  const [newTeamName, setNewTeamName] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const ownTeam = teams.find((t) => t.team_id === user.team_id)

  async function handleJoin(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await updateTeam(selectedTeamId)
      setSelectedTeamId('')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleCreate(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      // Two calls, not one atomic operation -- POST /teams only ever writes
      // teams.csv, and only AuthService has ever written users.csv.
      const team = await createTeam(newTeamName)
      await refreshTeams()
      await updateTeam(team.team_id)
      setNewTeamName('')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="admin-page">
      <div className="widget-card">
        <h2>Profile</h2>
        <p><strong>Name:</strong> {user.name}</p>
        <p><strong>Email:</strong> {user.email}</p>
        <p><strong>Role:</strong> {user.role}</p>
      </div>

      {user.role === 'team_member' && (
        <div className="widget-card">
          <h3>{user.team_id ? `Team: ${ownTeam?.name ?? user.team_id}` : "You don't have a team yet"}</h3>

          <form className="admin-form" onSubmit={handleJoin}>
            <label>
              {user.team_id ? 'Switch to a different team' : 'Join a team'}
              <select value={selectedTeamId} onChange={(e) => setSelectedTeamId(e.target.value)}>
                <option value="" disabled>Choose a team</option>
                {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.name}</option>)}
              </select>
            </label>
            <button type="submit" className="button" disabled={!selectedTeamId || submitting}>
              {user.team_id ? 'Switch team' : 'Join team'}
            </button>
          </form>

          {!user.team_id && (
            <form className="admin-form" onSubmit={handleCreate}>
              <label>
                Or create a new team
                <input
                  type="text"
                  value={newTeamName}
                  onChange={(e) => setNewTeamName(e.target.value)}
                  placeholder="Team name"
                  required
                />
              </label>
              <button type="submit" className="button" disabled={!newTeamName || submitting}>
                Create team
              </button>
            </form>
          )}

          {error && <p className="login-error">{error}</p>}
        </div>
      )}
    </div>
  )
}
