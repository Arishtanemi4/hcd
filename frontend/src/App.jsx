import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { getHealth } from './api/client'
import MainLayout from './layout/MainLayout'
import Login from './pages/Login'
import Signup from './pages/Signup'
import Survey from './pages/Survey'
import Admin from './pages/Admin'
import Profile from './pages/Profile'
import Dashboard from './pages/Dashboard'
import TeamHealth from './pages/TeamHealth'
import WorkingStyle from './pages/WorkingStyle'
import Comparison from './pages/Comparison'
import { AuthProvider, useAuth } from './context/AuthContext'
import { DashboardProvider } from './context/DashboardContext'
import { ToastProvider } from './context/ToastContext'

// Root component. Fetches the backend health check once on mount and hands
// the result down to the layout so the TopNav can show it. Auth gates
// everything below it: logged out sees Login, logged in sees the dashboard.
export default function App() {
  return (
    <AuthProvider>
      <AuthGate />
    </AuthProvider>
  )
}

function AuthGate() {
  const { user, loading } = useAuth()
  const [health, setHealth] = useState(null)
  const [healthError, setHealthError] = useState(null)
  const [authMode, setAuthMode] = useState('login') // 'login' | 'signup', logged-out only

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err) => setHealthError(err.message))
  }, [])

  if (loading) return null
  // Logged out: toggle between Login and Signup locally -- not a routed
  // path, since there's no router to hang a /signup path off down here.
  if (!user) {
    return authMode === 'login'
      ? <Login onSwitchToSignup={() => setAuthMode('signup')} />
      : <Signup onSwitchToLogin={() => setAuthMode('login')} />
  }

  return (
    <ToastProvider>
      <DashboardProvider>
        <Routes>
          <Route path="/" element={<MainLayout health={health} healthError={healthError} />} />
          <Route
            path="/survey/:surveyId"
            element={<MainLayout health={health} healthError={healthError}><Survey /></MainLayout>}
          />
          <Route
            path="/team-health"
            element={<MainLayout health={health} healthError={healthError}><TeamHealth /></MainLayout>}
          />
          <Route
            path="/working-style"
            element={<MainLayout health={health} healthError={healthError}><WorkingStyle /></MainLayout>}
          />
          <Route
            path="/comparison"
            element={<MainLayout health={health} healthError={healthError}><Comparison /></MainLayout>}
          />
          <Route
            path="/dashboard"
            element={<MainLayout health={health} healthError={healthError} page="dashboard"><Dashboard /></MainLayout>}
          />
          <Route path="/my-charts" element={<Navigate to="/dashboard" replace />} />
          <Route
            path="/profile"
            element={<MainLayout health={health} healthError={healthError}><Profile /></MainLayout>}
          />
          <Route
            path="/admin"
            element={
              <MainLayout health={health} healthError={healthError}>
                {/* Presentation only -- the backend re-checks the role on every request regardless. */}
                {(user.role === 'super_user' || user.role === 'team_member') ? <Admin /> : <Navigate to="/" replace />}
              </MainLayout>
            }
          />
        </Routes>
      </DashboardProvider>
    </ToastProvider>
  )
}
