import { NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useDashboard } from '../context/DashboardContext'

// Dashboard page nav. Overview/Team Health/Working Style/Comparison/My
// Charts don't have pages yet (later phases), so they stay static text.
// Survey and Admin are real routes. Admin is role-gated to super_user --
// presentation only, since the backend re-checks the role on every request
// regardless of what's shown here.
export default function LeftSidebar() {
  const { user } = useAuth()
  const { surveyId } = useDashboard()

  return (
    <nav className="left-sidebar">
      <ul>
        <li>Overview</li>
        <li>Team Health</li>
        <li>Working Style</li>
        <li>Comparison</li>
        <li>My Charts</li>
      </ul>
      <hr />
      <ul>
        <li><NavLink to={`/survey/${surveyId}`}>Survey</NavLink></li>
        {user.role === 'super_user' && <li><NavLink to="/admin">Admin</NavLink></li>}
      </ul>
    </nav>
  )
}
