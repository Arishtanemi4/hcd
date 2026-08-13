// A labelled empty card, used for loading/error/suppressed/not-available
// states across every widget so the app never shows a blank canvas where a
// message belongs.
export default function PlaceholderCard({ title, message, icon }) {
  return (
    <div className="placeholder-card">
      {icon === 'lock' && <span className="placeholder-icon">🔒</span>}
      {title && <div className="placeholder-title">{title}</div>}
      <p className="placeholder-message">{message}</p>
    </div>
  )
}
