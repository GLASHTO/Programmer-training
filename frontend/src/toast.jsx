import { createContext, use, useCallback, useState } from 'react'

const ToastContext = createContext(null)
/** toast('Текст') или toast('Текст', 'bad') */
export const useToast = () => use(ToastContext)

let nextId = 0

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const show = useCallback((text, kind = 'info') => {
    const id = nextId++
    setToasts((list) => [...list.slice(-2), { id, text, kind }])
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 4500)
  }, [])

  return (
    <ToastContext value={show}>
      {children}
      <div className="toasts" role="status">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.kind}`}>
            {t.text}
          </div>
        ))}
      </div>
    </ToastContext>
  )
}
