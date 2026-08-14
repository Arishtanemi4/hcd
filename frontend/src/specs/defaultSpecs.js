// Checked-in ChartSpecs for the default dashboard widgets -- rendered
// through the exact same SpecChart/resolve() path as every AI-generated
// chart. KPI_KEYS is a deliberate, hand-kept-in-sync duplicate of
// backend/services/metrics/service.py's KPI_ITEMS, the same "each place
// loads its own copy" pattern the backend already uses for the schema.
export const KPI_KEYS = {
  s1: ['s1.domain_knowledge', 's1.teamwork_collaboration', 's1.cognitive_load',
       's1.problem_solving_confidence', 's1.overall_productivity'],
  s2: ['s2.wellbeing', 's2.productivity', 's2.balance', 's2.cognitive_load', 's2.collaboration'],
}

function teamFilter(teamId) {
  return teamId ? [teamId] : []
}

function roundFilter(round) {
  return round ? [round] : []
}

// A short, readable placeholder title for a kpi spec's loading/error states
// -- the card itself shows the full schema label once data arrives, this is
// only ever seen briefly.
function humanize(key) {
  return key.split('.').slice(1).join(' ').replace(/_/g, ' ')
}

export function kpiSpecs(surveyId, teamId, round) {
  return KPI_KEYS[surveyId].map((key) => ({
    title: humanize(key),
    type: 'kpi',
    metrics: [key],
    group_by: 'none',
    aggregate: 'mean',
    filters: { team_ids: teamFilter(teamId), rounds: roundFilter(round) },
  }))
}

export function evolutionSpec(surveyId, teamId, round) {
  return {
    title: 'Evolution',
    type: 'line',
    metrics: KPI_KEYS[surveyId],
    group_by: 'round',
    aggregate: 'mean',
    filters: { team_ids: teamFilter(teamId), rounds: roundFilter(round) },
  }
}

export function disparitySpec(surveyId, metricKey, round) {
  return {
    title: 'Inter-Team Disparity',
    type: 'bar',
    metrics: [metricKey],
    group_by: 'team',
    aggregate: 'mean',
    filters: { team_ids: [], rounds: roundFilter(round) },
  }
}
