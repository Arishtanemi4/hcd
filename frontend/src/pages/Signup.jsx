import { useState } from 'react'
import { useAuth } from '../context/AuthContext'

const TEAMS = [
  { team_id: 'team-a', label: 'Team A' },
  { team_id: 'team-b', label: 'Team B' },
  { team_id: 'team-c', label: 'Team C' },
  { team_id: 'team-d', label: 'Team D' },
]

// Reached only by toggling out of Login (see App.jsx) -- not a routed path.
// Mirrors Login.jsx's markup/classes so the two forms read as one flow.
// Always creates a team_member account; AuthContext.signup() logs the new
// user straight in on success, same as login() does.
export default function Signup({ onSwitchToLogin }) {
  const { signup } = useAuth()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [teamId, setTeamId] = useState(TEAMS[0].team_id)
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await signup(name, email, password, teamId)
    } catch (err) {
      // Leaves the fields as-is -- on a duplicate email the user just
      // changes the email, no retyping everything else.
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-page">
      <form className="widget-card login-form" onSubmit={handleSubmit}>
        <h1 className="login-brand">HCD</h1>
        <p className="login-subtitle">Create your account</p>
        <label>
          Name
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
            required
          />
        </label>
        <label>
          Team
          <select value={teamId} onChange={(e) => setTeamId(e.target.value)}>
            {TEAMS.map((t) => <option key={t.team_id} value={t.team_id}>{t.label}</option>)}
          </select>
        </label>
        {error && <p className="login-error">{error}</p>}
        <button type="submit" className="button" disabled={submitting}>
          {submitting ? 'Creating account…' : 'Create account'}
        </button>
        <button type="button" className="login-switch" onClick={onSwitchToLogin}>
          Already have an account? Log in
        </button>
      </form>
    </div>
  )
}
