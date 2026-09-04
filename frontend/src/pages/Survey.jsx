import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getSurveySchema, getTeammates, submitSurveyResponses } from '../api/client'
import { useAuth } from '../context/AuthContext'
import PlaceholderCard from '../widgets/PlaceholderCard'
import NoticeCard from '../components/charts/NoticeCard'

// The schema-driven survey form. Self-report surveys (s1) render the form
// straight away; peer-rated surveys (s2) first ask who is being rated.
export default function Survey() {
  const { surveyId } = useParams()
  const { user } = useAuth()
  const [schema, setSchema] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    setSchema(null)
    setError(null)
    getSurveySchema(surveyId).then(setSchema).catch((err) => setError(err.message))
  }, [surveyId])

  // Presentation only -- require_team() 403s this server-side regardless.
  if (user.role === 'team_member' && !user.team_id) {
    return (
      <div className="admin-page">
        <NoticeCard title="Survey" message="You need a team before you can submit this survey." icon="lock" />
        <Link to="/profile" className="button">Go to Profile</Link>
      </div>
    )
  }

  if (error) return <PlaceholderCard title="Survey" message="Could not load this survey" />
  if (!schema) return <PlaceholderCard title="Survey" message="Loading…" />

  return schema.rating_model === 'peer'
    ? <PeerSurveyForm schema={schema} surveyId={surveyId} />
    : <SurveyForm schema={schema} surveyId={surveyId} subjectRef={null} />
}

function PeerSurveyForm({ schema, surveyId }) {
  const [teammates, setTeammates] = useState(null)
  const [error, setError] = useState(null)
  const [target, setTarget] = useState('')

  useEffect(() => {
    getTeammates(surveyId).then(setTeammates).catch((err) => setError(err.message))
  }, [surveyId])

  if (error) return <PlaceholderCard title={schema.title} message="Could not load your team" />
  if (!teammates) return <PlaceholderCard title={schema.title} message="Loading…" />

  return (
    <div>
      <div className="widget-card survey-target-picker">
        <label>
          Who are you rating?
          <select value={target} onChange={(e) => setTarget(e.target.value)}>
            <option value="" disabled>Choose a teammate</option>
            {teammates.map((t) => <option key={t.user_id} value={t.email}>{t.name}</option>)}
          </select>
        </label>
      </div>
      {/* Keyed by target so picking a different teammate starts a fresh
          form -- the same dropdown stays put, so rating the next person
          doesn't need any re-navigation. */}
      {target && <SurveyForm key={target} schema={schema} surveyId={surveyId} subjectRef={target} />}
    </div>
  )
}

function SurveyForm({ schema, surveyId, subjectRef }) {
  const [answers, setAnswers] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const allItems = schema.sections.flatMap((s) => s.items)
  const allAnswered = allItems.every((item) => answers[item.key] !== undefined)

  function setAnswer(key, value) {
    setResult(null)
    setAnswers((prev) => ({ ...prev, [key]: value }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const res = await submitSurveyResponses(surveyId, { subject_ref: subjectRef, answers })
      setResult(res)
      setAnswers({})
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="widget-card survey-form" onSubmit={handleSubmit}>
      <h2>{schema.title}</h2>
      {schema.scale.assumed && (
        <p className="widget-footnote">
          This survey's answer scale ({schema.scale.min}–{schema.scale.max}) is an assumption, not confirmed by the source document.
        </p>
      )}
      {schema.sections.map((section) => (
        <fieldset key={section.name} className="survey-section">
          <legend>{section.name}</legend>
          {section.items.map((item) => (
            <SurveyItem
              key={item.key}
              item={item}
              scale={schema.scale}
              value={answers[item.key]}
              onChange={(v) => setAnswer(item.key, v)}
            />
          ))}
        </fieldset>
      ))}
      {error && <p className="login-error">{error}</p>}
      {result && <p className="survey-success">Submitted — filed under round {result.round}.</p>}
      <button type="submit" className="button" disabled={!allAnswered || submitting}>
        {submitting ? 'Submitting…' : 'Submit'}
      </button>
    </form>
  )
}

function SurveyItem({ item, scale, value, onChange }) {
  if (item.type === 'categorical') {
    return (
      <label className="survey-item">
        {item.label}
        <select value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
          <option value="" disabled>Choose one</option>
          {item.options.map((opt) => <option key={opt} value={opt}>{opt}</option>)}
        </select>
      </label>
    )
  }

  if (item.type === 'text') {
    return (
      <label className="survey-item">
        {item.label}
        <input type="text" value={value ?? ''} onChange={(e) => onChange(e.target.value)} />
      </label>
    )
  }

  // likert -- one button per point on the scale (5 for likert5, 10 for rating10).
  const points = []
  for (let p = scale.min; p <= scale.max; p++) points.push(p)

  return (
    <div className="survey-item">
      <p>{item.label}</p>
      <div className="survey-scale-row">
        {points.map((p) => (
          <button
            type="button"
            key={p}
            className={value === p ? 'survey-scale-point selected' : 'survey-scale-point'}
            onClick={() => onChange(p)}
          >
            {p}
          </button>
        ))}
      </div>
      {scale.labels.length > 0 && (
        <div className="survey-scale-labels">
          <span>{scale.labels[0]}</span>
          <span>{scale.labels[scale.labels.length - 1]}</span>
        </div>
      )}
    </div>
  )
}
