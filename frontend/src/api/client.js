// Small fetch wrapper so every API call shares one base URL, the bearer
// token, and one error convention.
const BASE_URL = 'http://localhost:8000/api'
const TOKEN_KEY = 'hcd_token'

async function apiFetch(path, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY)
  const headers = { ...options.headers }
  if (token) headers.Authorization = `Bearer ${token}`
  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers })
  if (!res.ok) {
    throw new Error(`API error ${res.status} on ${path}`)
  }
  return res.json()
}

export function getHealth() {
  return apiFetch('/health')
}

export function login(email, password) {
  return apiFetch('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
}

export function getCurrentUser() {
  return apiFetch('/auth/me')
}

export function getKpis(surveyId, teamId, round) {
  const p = new URLSearchParams({ survey_id: surveyId })
  if (teamId) p.set('team_id', teamId)
  if (round) p.set('round', round)
  return apiFetch(`/metrics/kpis?${p}`)
}

export function getDisc(surveyId, teamId, round) {
  const p = new URLSearchParams({ survey_id: surveyId })
  if (teamId) p.set('team_id', teamId)
  if (round) p.set('round', round)
  return apiFetch(`/metrics/disc?${p}`)
}

export function getMe(surveyId) {
  return apiFetch(`/metrics/me?${new URLSearchParams({ survey_id: surveyId })}`)
}

export function getEvolution(surveyId, teamId) {
  const p = new URLSearchParams({ survey_id: surveyId })
  if (teamId) p.set('team_id', teamId)
  return apiFetch(`/metrics/evolution?${p}`)
}

export function getDisparity(surveyId, metric, round) {
  const p = new URLSearchParams({ survey_id: surveyId, metric })
  if (round) p.set('round', round)
  return apiFetch(`/metrics/disparity?${p}`)
}

export function getSurveys() {
  return apiFetch('/surveys')
}

export function getSurveySchema(surveyId) {
  return apiFetch(`/surveys/${surveyId}/schema`)
}

export function getTeammates(surveyId) {
  return apiFetch(`/surveys/${surveyId}/teammates`)
}

export function submitSurveyResponses(surveyId, body) {
  return apiFetch(`/surveys/${surveyId}/responses`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function uploadSurveyCsv(surveyId, formData) {
  // No Content-Type here -- the browser sets the multipart boundary itself.
  return apiFetch(`/surveys/${surveyId}/upload`, { method: 'POST', body: formData })
}

export { apiFetch, BASE_URL, TOKEN_KEY }
