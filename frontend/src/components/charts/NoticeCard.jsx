// A labelled, non-error notice -- used for a chart's "suppressed" (too few
// responses to show anonymously) and "empty" (no rows match the filters)
// states, which are normal outcomes, not failures.
export default function NoticeCard({ title, message, icon }) {
  return (
    <div className="widget-card notice-card">
      {title && <h3>{title}</h3>}
      {icon === 'lock' && <span className="placeholder-icon">🔒</span>}
      <p className="placeholder-message">{message}</p>
    </div>
  )
}
