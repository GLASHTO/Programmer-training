import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { useAuth } from '../auth.jsx'

const TEXT = {
  login: {
    title: 'С возвращением',
    submit: 'Войти',
    question: 'Ещё нет аккаунта?',
    other: 'Зарегистрироваться',
    to: '/register',
  },
  register: {
    title: 'Новый участник',
    submit: 'Создать аккаунт',
    question: 'Уже есть аккаунт?',
    other: 'Войти',
    to: '/login',
  },
}

export default function AuthPage({ mode }) {
  const text = TEXT[mode]
  const auth = useAuth()
  const location = useLocation()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const isNew = mode === 'register'

  const submit = async (event) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      await auth[mode](form.get('username').trim(), form.get('password'))
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <main className="auth">
      <div className="auth-form">
        <form onSubmit={submit}>
          <h1>{text.title}</h1>
          <label>
            Имя пользователя
            <input name="username" autoComplete="username" required autoFocus maxLength={24} />
          </label>
          <label>
            Пароль
            <input
              name="password"
              type="password"
              required
              minLength={isNew ? 6 : undefined}
              autoComplete={isNew ? 'new-password' : 'current-password'}
            />
            {isNew && <small>Не короче 6 символов</small>}
          </label>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <button className="btn primary" disabled={busy}>
            {busy ? 'Секунду…' : text.submit}
          </button>
          <p className="muted">
            {text.question}{' '}
            <Link to={text.to} state={location.state}>
              {text.other}
            </Link>
          </p>
        </form>
      </div>
      <div className="auth-track">
        <p className="auth-title">Code Battle Arena</p>
        <p className="auth-lead">Решайте задачи на Python, соревнуйтесь в гонках и поднимайтесь в рейтинге.</p>
        <div className="auth-lanes" aria-hidden="true">
          {[1, 2, 3, 4, 5].map((n) => (
            <div key={n}>
              <span className="bib">{n}</span>
            </div>
          ))}
        </div>
      </div>
    </main>
  )
}
