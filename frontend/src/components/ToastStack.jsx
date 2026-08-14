import { useToast } from '../context/ToastContext'

// Fixed-position stack of error toasts, rendered once at the shell level.
// Click to dismiss early; otherwise ToastContext clears each one on its own timer.
export default function ToastStack() {
  const { toasts, dismissToast } = useToast()
  if (toasts.length === 0) return null

  return (
    <div className="toast-stack">
      {toasts.map((t) => (
        <button key={t.id} type="button" className="toast" onClick={() => dismissToast(t.id)}>
          {t.message}
        </button>
      ))}
    </div>
  )
}
