import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { post, useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import { Loaded } from '../components/ui.jsx'
import { membersCount, points } from '../format.js'

function CreateTeam() {
  const navigate = useNavigate()
  const { refresh } = useAuth()
  const [error, setError] = useState('')
  const submit = async (event) => {
    event.preventDefault()
    const team_name = new FormData(event.currentTarget).get('team_name')
    try {
      const team = await post('/teams', { team_name })
      await refresh()
      navigate(`/teams/${team.id}`)
    } catch (e) {
      setError(e.message)
    }
  }
  return (
    <form onSubmit={submit} className="join">
      <input name="team_name" aria-label="Название команды" placeholder="Название команды" maxLength={40} required />
      <button className="btn primary">Создать команду</button>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}

export default function Teams() {
  const { user } = useAuth()
  const request = useApi('/teams')
  return (
    <main className="page">
      <h1>Команды</h1>
      <p className="lead">Очки за решённые задачи идут и вам, и вашей команде.</p>
      {user.team_id ? (
        <Link className="btn primary" to={`/teams/${user.team_id}`}>
          Моя команда
        </Link>
      ) : (
        <CreateTeam />
      )}
      <Loaded request={request}>
        {(teams) =>
          teams.length ? (
            <ul className="list">
              {teams.map((team) => (
                <li key={team.id}>
                  <Link to={`/teams/${team.id}`} className="team-row">
                    <span className="task-title">{team.team_name}</span>
                    <span className="muted">{membersCount(team.members_count)}</span>
                    <span>{points(team.score)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty">Команд пока нет. Создайте первую.</p>
          )
        }
      </Loaded>
    </main>
  )
}
