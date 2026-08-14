import { createContext, useCallback, useContext, useRef, useState } from 'react'

const ToastContext = createContext(null)
const AUTO_DISMISS_MS = 5000

// A small stack of dismissible error notices for mutations that have no
// dedicated inline error UI of their own (chart save/delete, insights
// refresh). Forms with their own inline error text (Login, Survey, Admin,
// the AI generate panel) keep that instead -- toasts are for failures that
// would otherwise go unnoticed or wipe out state the user still wants.
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const nextId = useRef(0)

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const pushToast = useCallback((message) => {
    const id = nextId.current++
    setToasts((prev) => [...prev, { id, message }])
    setTimeout(() => dismissToast(id), AUTO_DISMISS_MS)
  }, [dismissToast])

  return (
    <ToastContext.Provider value={{ toasts, pushToast, dismissToast }}>
      {children}
    </ToastContext.Provider>
  )
}

export function useToast() {
  return useContext(ToastContext)
}
