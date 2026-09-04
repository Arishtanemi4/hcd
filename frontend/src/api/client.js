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
    let detail = null
    try { detail = (await res.json()).detail } catch { /* body wasn't JSON */ }
    throw new Error(detail || `API error ${res.status} on ${path}`)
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

export function signup(name, email, password) {
  // team_id is omitted entirely as of Phase 8 -- a new account starts
  // team-less and joins or creates a team afterward from /profile.
  return apiFetch('/auth/signup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, email, password }),
  })
}

export function getTeams() {
  return apiFetch('/teams')
}

export function createTeam(name) {
  return apiFetch('/teams', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  })
}

export function updateMyTeam(teamId) {
  return apiFetch('/auth/me/team', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ team_id: teamId }),
  })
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

export function resolveChart(spec) {
  return apiFetch('/charts/resolve', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(spec),
  })
}

export function listCharts(surveyId, page) {
  const p = new URLSearchParams({ survey_id: surveyId })
  if (page) p.set('page', page)
  return apiFetch(`/charts?${p}`)
}

export function saveChart(body) {
  return apiFetch('/charts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function deleteChart(chartId) {
  return apiFetch(`/charts/${chartId}`, { method: 'DELETE' })
}

export function reorderCharts(body) {
  return apiFetch('/charts/reorder', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function customizeChart(prompt, surveyId, page) {
  return apiFetch('/ai/customize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt, survey_id: surveyId, page }),
  })
}

export function getAiInsights(surveyId, teamId, round) {
  const p = new URLSearchParams({ survey_id: surveyId })
  if (teamId) p.set('team_id', teamId)
  if (round) p.set('round', round)
  return apiFetch(`/ai/insights?${p}`)
}

export function refreshAiInsights(surveyId, teamId, round) {
  const p = new URLSearchParams({ survey_id: surveyId })
  if (teamId) p.set('team_id', teamId)
  if (round) p.set('round', round)
  return apiFetch(`/ai/insights/refresh?${p}`, { method: 'POST' })
}

export { apiFetch, BASE_URL, TOKEN_KEY }
