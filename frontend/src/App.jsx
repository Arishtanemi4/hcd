import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { getHealth } from './api/client'
import MainLayout from './layout/MainLayout'
import Login from './pages/Login'
import Survey from './pages/Survey'
import Admin from './pages/Admin'
import MyCharts from './pages/MyCharts'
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

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err) => setHealthError(err.message))
  }, [])

  if (loading) return null
  // Logged out: every path shows Login -- there's nothing else to route to yet.
  if (!user) return <Login />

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
            path="/my-charts"
            element={<MainLayout health={health} healthError={healthError} page="my-charts"><MyCharts /></MainLayout>}
          />
          <Route
            path="/admin"
            element={
              <MainLayout health={health} healthError={healthError}>
                {/* Presentation only -- the backend re-checks the role on every request regardless. */}
                {user.role === 'super_user' ? <Admin /> : <Navigate to="/" replace />}
              </MainLayout>
            }
          />
        </Routes>
      </DashboardProvider>
    </ToastProvider>
  )
}
