import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getSurveys, uploadSurveyCsv } from '../api/client'
import { useAuth } from '../context/AuthContext'
import PlaceholderCard from '../widgets/PlaceholderCard'
import NoticeCard from '../components/charts/NoticeCard'

// CSV upload page -- team_member and super_user as of Phase 7 (was
// super_user-only); the role gate lives in App.jsx/LeftSidebar.jsx, not
// here. The result panel below the form is also the only "preview" this
// pipeline has -- there's no separate pre-commit step, so the errors table
// is what tells the uploader whether the import went well.
export default function Admin() {
  const { user } = useAuth()
  const [surveys, setSurveys] = useState(null)
  const [error, setError] = useState(null)
  const [surveyId, setSurveyId] = useState('')
  const [file, setFile] = useState(null)
  const [round, setRound] = useState('')
  const [subjectColumn, setSubjectColumn] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [uploadError, setUploadError] = useState(null)

  useEffect(() => {
    getSurveys()
      .then((data) => {
        setSurveys(data)
        if (data.length > 0) setSurveyId(data[0].survey_id)
      })
      .catch((err) => setError(err.message))
  }, [])

  // Presentation only -- require_team() 403s this server-side regardless.
  // This notice exists to explain the block, not to be the block itself.
  if (user.role === 'team_member' && !user.team_id) {
    return (
      <div className="admin-page">
        <NoticeCard title="Admin" message="You need a team before you can upload data." icon="lock" />
        <Link to="/profile" className="button">Go to Profile</Link>
      </div>
    )
  }

  if (error) return <PlaceholderCard title="Admin" message="Could not load surveys" />
  if (!surveys) return <PlaceholderCard title="Admin" message="Loading…" />

  async function handleSubmit(e) {
    e.preventDefault()
    setUploadError(null)
    setResult(null)
    setSubmitting(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('round', round)
      if (subjectColumn) formData.append('subject_column', subjectColumn)
      const res = await uploadSurveyCsv(surveyId, formData)
      setResult(res)
    } catch (err) {
      setUploadError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="admin-page">
      <form className="widget-card admin-form" onSubmit={handleSubmit}>
        <h2>Upload survey data</h2>
        <label>
          Survey
          <select value={surveyId} onChange={(e) => setSurveyId(e.target.value)}>
            {surveys.map((s) => <option key={s.survey_id} value={s.survey_id}>{s.title}</option>)}
          </select>
        </label>
        <label>
          CSV file
          <input type="file" accept=".csv" onChange={(e) => setFile(e.target.files[0] ?? null)} required />
        </label>
        <label>
          Round
          <input
            type="number"
            value={round}
            onChange={(e) => setRound(e.target.value)}
            placeholder="Which round is this data from?"
            required
          />
        </label>
        <label>
          Subject column (optional)
          <input
            type="text"
            value={subjectColumn}
            onChange={(e) => setSubjectColumn(e.target.value)}
            placeholder="Column identifying the person, if any"
          />
        </label>
        {uploadError && <p className="login-error">{uploadError}</p>}
        <button type="submit" className="button" disabled={!file || !round || submitting}>
          {submitting ? 'Uploading…' : 'Upload'}
        </button>
      </form>

      {result && <UploadResult result={result} />}
    </div>
  )
}

function UploadResult({ result }) {
  return (
    <div className="widget-card admin-result">
      <h3>Upload result</h3>
      <p>{result.rows_added} rows added, {result.rows_rejected} rows rejected.</p>
      <p className="widget-footnote">Raw file kept at {result.raw_file}</p>
      {result.ignored_columns.length > 0 && (
        <p className="widget-footnote">Ignored columns: {result.ignored_columns.join(', ')}</p>
      )}
      {result.unmapped_columns.length > 0 && (
        <p className="widget-footnote">Unmapped columns: {result.unmapped_columns.join(', ')}</p>
      )}
      {result.errors.length > 0 && (
        <table className="results-table">
          <thead>
            <tr><th>Row</th><th>Column</th><th>Reason</th></tr>
          </thead>
          <tbody>
            {result.errors.map((e, i) => (
              <tr key={i}><td>{e.row}</td><td>{e.column}</td><td>{e.reason}</td></tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
