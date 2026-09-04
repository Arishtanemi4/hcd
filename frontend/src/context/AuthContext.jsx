import { createContext, useContext, useEffect, useState } from 'react'
import { login as apiLogin, getCurrentUser, signup as apiSignup, updateMyTeam, TOKEN_KEY } from '../api/client'

// Holds who is logged in and the token proving it. The role here is
// presentation only -- every endpoint re-derives the role from the token
// server-side, so hiding a nav item is never the actual security boundary.
const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!localStorage.getItem(TOKEN_KEY)) {
      setLoading(false)
      return
    }
    getCurrentUser()
      .then(setUser)
      .catch(() => localStorage.removeItem(TOKEN_KEY))
      .finally(() => setLoading(false))
  }, [])

  async function login(email, password) {
    const { token, user: loggedInUser } = await apiLogin(email, password)
    localStorage.setItem(TOKEN_KEY, token)
    setUser(loggedInUser)
  }

  async function signup(name, email, password) {
    const { token, user: newUser } = await apiSignup(name, email, password)
    localStorage.setItem(TOKEN_KEY, token)
    setUser(newUser)
  }

  // Joins, switches, or first-sets the caller's team from /profile. The
  // endpoint returns the updated user object directly (same shape as
  // login/me), so this can set it in place -- no re-login, no reload.
  async function updateTeam(teamId) {
    const updatedUser = await updateMyTeam(teamId)
    setUser(updatedUser)
  }

  function logout() {
    localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, updateTeam, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
