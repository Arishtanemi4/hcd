import { useState } from 'react'
import { useAuth } from '../context/AuthContext'

// The public login page. Plain email/password form; on success AuthContext
// stores the token and App.jsx swaps this out for the dashboard shell.
// onSwitchToSignup toggles App.jsx's logged-out view to Signup.
export default function Login({ onSwitchToSignup }) {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await login(email, password)
    } catch {
      setError('Invalid email or password')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-page">
      <form className="widget-card login-form" onSubmit={handleSubmit}>
        <h1 className="login-brand">HCD</h1>
        <p className="login-subtitle">Sign in to your dashboard</p>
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
            autoComplete="current-password"
            required
          />
        </label>
        {error && <p className="login-error">{error}</p>}
        <button type="submit" className="button" disabled={submitting}>
          {submitting ? 'Signing in…' : 'Sign in'}
        </button>
        <button type="button" className="login-switch" onClick={onSwitchToSignup}>
          Create an account
        </button>
      </form>
    </div>
  )
}
