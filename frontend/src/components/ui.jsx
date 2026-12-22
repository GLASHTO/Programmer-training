import { useRef, useState } from 'react'

import { useToast } from '../toast.jsx'

export function Loading() {
  return (
    <div className="loading" role="status">
      <span className="loading-lane" aria-hidden="true" />
      Загружаем…
    </div>
  )
}

/** Пока данных нет — загрузка или ошибка с повтором; дальше содержимое. */
export function Loaded({ request, children }) {
  const { data, error, reload } = request
  if (data) return children(data)
  if (!error) return <Loading />
  return (
    <div className="page empty">
      <h1>{error.status === 404 ? 'Не нашли' : 'Не загрузилось'}</h1>
      <p>{error.message}</p>
      <button className="btn" onClick={reload}>
        Попробовать снова
      </button>
    </div>
  )
}

/** Кнопка с асинхронным действием: блокируется на время запроса, ошибку показывает сама. */
export function ActionButton({ action, children, ...props }) {
  const [busy, setBusy] = useState(false)
  const toast = useToast()
  const run = async () => {
    setBusy(true)
    try {
      await action()
    } catch (error) {
      toast(error.message, 'bad')
    } finally {
      setBusy(false)
    }
  }
  return (
    <button type="button" className="btn" {...props} disabled={busy || props.disabled} onClick={run}>
      {children}
    </button>
  )
}

/** То же действие, но с подтверждением. */
export function ConfirmButton({ title, text, confirm, action, children, className = 'btn' }) {
  const dialog = useRef(null)
  return (
    <>
      <button type="button" className={className} onClick={() => dialog.current.showModal()}>
        {children}
      </button>
      <dialog ref={dialog} className="dialog">
        <h2>{title}</h2>
        <p>{text}</p>
        <div className="row">
          <ActionButton
            className="btn danger"
            action={async () => {
              try {
                await action()
              } finally {
                dialog.current?.close()
              }
            }}
          >
            {confirm}
          </ActionButton>
          <button type="button" className="btn" onClick={() => dialog.current.close()}>
            Отмена
          </button>
        </div>
      </dialog>
    </>
  )
}

export function Tabs({ value, onChange, options, label }) {
  return (
    <div className="tabs" role="group" aria-label={label}>
      {Object.entries(options).map(([key, text]) => (
        <button key={key} type="button" aria-pressed={value === key} onClick={() => onChange(key)}>
          {text}
        </button>
      ))}
    </div>
  )
}
