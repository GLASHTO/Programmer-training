import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { put, useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import { Loaded } from '../components/ui.jsx'
import { dateTime } from '../format.js'
import { useToast } from '../toast.jsx'

function PasswordForm() {
  const toast = useToast()
  const [error, setError] = useState('')
  const submit = async (event) => {
    event.preventDefault()
    const form = event.currentTarget
    setError('')
    try {
      await put('/auth/password', Object.fromEntries(new FormData(form)))
      form.reset()
      toast('Пароль изменён')
    } catch (e) {
      setError(e.message)
    }
  }
  return (
    <form onSubmit={submit} className="stack">
      <h2>Сменить пароль</h2>
      <label>
        Текущий пароль
        <input name="old_password" type="password" autoComplete="current-password" required />
      </label>
      <label>
        Новый пароль
        <input name="new_password" type="password" autoComplete="new-password" minLength={6} required />
      </label>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <button className="btn">Сменить пароль</button>
    </form>
  )
}

export default function Profile() {
  const { id } = useParams()
  const { user } = useAuth()
  const request = useApi(`/users/${id}/profile`)

  return (
    <Loaded request={request}>
      {(p) => (
        <main className="page">
          <h1>{p.username}</h1>
          <p className="lead">
            {p.team_id ? (
              <>
                Команда <Link to={`/teams/${p.team_id}`}>{p.team_name}</Link>
              </>
            ) : (
              'Без команды'
            )}
          </p>
          <dl className="stats">
            <div>
              <dt>Место</dt>
              <dd>{p.rank}</dd>
            </div>
            <div>
              <dt>Очки</dt>
              <dd>{p.score}</dd>
            </div>
            <div>
              <dt>Решено</dt>
              <dd>
                {p.solved_tasks}
                <small> из {p.total_tasks}</small>
              </dd>
            </div>
            <div>
              <dt>Попытки</dt>
              <dd>{p.attempts}</dd>
            </div>
          </dl>
          <div className="columns">
            <section>
              <h2>Решённые задачи</h2>
              {p.solved.length ? (
                <ul className="list">
                  {p.solved.map((task) => (
                    <li key={task.task_id}>
                      <Link to={`/tasks/${task.task_id}`} className="team-row">
                        <span className="task-title">{task.title}</span>
                        <span className="muted">{task.solved_at && dateTime(task.solved_at)}</span>
                        <span className="num">{task.task_score}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="muted">Пока ни одной.</p>
              )}
            </section>
            {p.id === user.id && <PasswordForm />}
          </div>
        </main>
      )}
    </Loaded>
  )
}
