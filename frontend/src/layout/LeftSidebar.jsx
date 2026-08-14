import { NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useDashboard } from '../context/DashboardContext'

// One glyph per nav item so a collapsed rail still shows something
// identifiable -- same "small emoji glyph, no icon library" pattern the app
// already uses elsewhere (e.g. NoticeCard's 🔒).
const ICONS = {
  Overview: '🏠',
  'Team Health': '💓',
  'Working Style': '🎭',
  Comparison: '⚖️',
  'My Charts': '📊',
  Survey: '📝',
  Admin: '🛠️',
}

// Dashboard page nav. Overview/Team Health/Working Style/Comparison don't
// have pages yet (later phases), so they stay static text. Survey, My
// Charts, and Admin are real routes. Admin is role-gated to super_user --
// presentation only, since the backend re-checks the role on every request
// regardless of what's shown here. `collapsed` shrinks the nav to an icon
// rail; labels stay in the DOM as `title` attributes so a hover still shows
// the full name.
export default function LeftSidebar({ collapsed, onToggle }) {
  const { user } = useAuth()
  const { surveyId } = useDashboard()

  function Item({ to, end, label }) {
    return (
      <li>
        <NavLink to={to} end={end} title={collapsed ? label : undefined}>
          <span aria-hidden="true">{ICONS[label]}</span>
          {!collapsed && <span className="left-sidebar-label">{label}</span>}
        </NavLink>
      </li>
    )
  }

  return (
    <nav className={`left-sidebar${collapsed ? ' collapsed' : ''}`}>
      <button type="button" className="left-sidebar-toggle" onClick={onToggle} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
        {collapsed ? '»' : '«'}
      </button>
      <ul>
        <Item to="/" end label="Overview" />
        <li title={collapsed ? 'Team Health' : undefined}>
          <span aria-hidden="true">{ICONS['Team Health']}</span>
          {!collapsed && <span className="left-sidebar-label">Team Health</span>}
        </li>
        <li title={collapsed ? 'Working Style' : undefined}>
          <span aria-hidden="true">{ICONS['Working Style']}</span>
          {!collapsed && <span className="left-sidebar-label">Working Style</span>}
        </li>
        <li title={collapsed ? 'Comparison' : undefined}>
          <span aria-hidden="true">{ICONS.Comparison}</span>
          {!collapsed && <span className="left-sidebar-label">Comparison</span>}
        </li>
        <Item to="/my-charts" label="My Charts" />
      </ul>
      <hr />
      <ul>
        <Item to={`/survey/${surveyId}`} label="Survey" />
        {user.role === 'super_user' && <Item to="/admin" label="Admin" />}
      </ul>
    </nav>
  )
}
