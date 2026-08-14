import { useState } from 'react'
import { customizeChart, saveChart } from '../api/client'
import { useDashboard } from '../context/DashboardContext'
import { useToast } from '../context/ToastContext'
import SpecChart from '../components/charts/SpecChart'

const MAX_PROMPT_LENGTH = 500

// The AI prompt panel: type a request, get a chart preview, add it to the
// current dashboard page or discard it. Wired to POST /api/ai/customize --
// the model never sees data, only returns a validated ChartSpec, which the
// resolver (the same one every chart in the app uses) turns into numbers.
// `open`/`onClose` only matter below the 1200px breakpoint, where this
// becomes a slide-over instead of a static column (see theme.css).
export default function RightSidebar({ health, open = false, onClose }) {
  const { surveyId, page, addChart } = useDashboard()
  const { pushToast } = useToast()
  const [prompt, setPrompt] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null) // {chart_spec, resolved} on success
  const [error, setError] = useState(null)
  const [history, setHistory] = useState([])

  if (health?.ai_configured === false) {
    return (
      <aside className={`right-sidebar${open ? ' open' : ''}`}>
        <button type="button" className="right-sidebar-close" onClick={onClose} aria-label="Close">✕</button>
        <h3>Ask for a chart</h3>
        <textarea placeholder="AI is not configured" disabled />
        <p className="widget-footnote">AI is not configured.</p>
        <button className="button" disabled>Generate</button>
      </aside>
    )
  }

  async function handleGenerate() {
    if (!prompt.trim() || loading) return
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const res = await customizeChart(prompt, surveyId, page)
      if (res.ok) {
        setResult(res)
        setHistory((prev) => [prompt, ...prev.filter((p) => p !== prompt)].slice(0, 5))
      } else if (res.configured === false) {
        setError('AI is not configured')
      } else {
        // Failure is a normal outcome here, not an exception -- the prompt
        // text stays in the textarea so the user can edit rather than retype.
        setError(res.error)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleAdd() {
    try {
      const saved = await saveChart({
        survey_id: surveyId, page, title: result.chart_spec.title,
        spec: result.chart_spec, source_prompt: prompt,
      })
      addChart(saved)
      setResult(null)
      setPrompt('')
    } catch (err) {
      // Leave the preview and prompt in place -- a failed save shouldn't
      // cost the user their generated chart.
      pushToast(`Could not save chart: ${err.message}`)
    }
  }

  function handleDiscard() {
    // Nothing was persisted yet -- customize() never saves on its own, only
    // "Add to dashboard" does -- so discarding is just clearing local state.
    setResult(null)
  }

  return (
    <aside className={`right-sidebar${open ? ' open' : ''}`}>
      <button type="button" className="right-sidebar-close" onClick={onClose} aria-label="Close">✕</button>
      <h3>Ask for a chart</h3>
      <textarea
        value={prompt}
        maxLength={MAX_PROMPT_LENGTH}
        placeholder="e.g. compare cognitive load across teams"
        onChange={(e) => setPrompt(e.target.value)}
        disabled={loading}
      />
      <div className="right-sidebar-counter">{prompt.length} / {MAX_PROMPT_LENGTH}</div>
      <button className="button" onClick={handleGenerate} disabled={loading || !prompt.trim()}>
        {loading ? 'Thinking…' : 'Generate'}
      </button>

      {error && <p className="login-error">{error}</p>}

      {result && (
        <div className="right-sidebar-preview">
          <SpecChart spec={result.chart_spec} />
          <div className="right-sidebar-actions">
            <button className="button" onClick={handleAdd}>Add to dashboard</button>
            <button className="button" onClick={handleDiscard}>Discard</button>
          </div>
        </div>
      )}

      {history.length > 0 && (
        <div className="right-sidebar-history">
          <p className="widget-footnote">Recent prompts</p>
          <ul>
            {history.map((p) => (
              <li key={p}>
                <button type="button" className="right-sidebar-history-item" onClick={() => setPrompt(p)}>{p}</button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </aside>
  )
}
