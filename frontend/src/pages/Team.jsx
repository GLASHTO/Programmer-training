import { Link, useNavigate, useParams } from 'react-router-dom'

import { del, post, useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import { ActionButton, ConfirmButton, Loaded } from '../components/ui.jsx'
import { membersCount, points } from '../format.js'

export default function Team() {
  const { id } = useParams()
  const { user, refresh } = useAuth()
  const navigate = useNavigate()
  const request = useApi(`/teams/${id}`)

  return (
    <Loaded request={request}>
      {(team) => {
        const isOwner = team.owner_id === user.id
        const isMember = team.id === user.team_id
        return (
          <main className="page">
            <Link to="/teams">Все команды</Link>
            <h1>{team.team_name}</h1>
            <p className="lead">
              {points(team.score)}, {membersCount(team.members_count)}
            </p>
            <ul className="list">
              {team.members.map((member) => (
                <li key={member.id} className="member">
                  <span>
                    <Link to={`/users/${member.id}`}>{member.username}</Link>
                    {member.id === team.owner_id && <span className="muted"> капитан</span>}
                  </span>
                  <span>{points(member.score)}</span>
                  {isOwner && member.id !== user.id && (
                    <ConfirmButton
                      className="btn small"
                      title={`Исключить ${member.username}?`}
                      text="Игрок сможет вступить снова."
                      confirm="Исключить"
                      action={async () => request.setData(await del(`/teams/${team.id}/members/${member.id}`))}
                    >
                      Исключить
                    </ConfirmButton>
                  )}
                </li>
              ))}
            </ul>
            {!user.team_id && (
              <ActionButton
                className="btn primary"
                action={async () => {
                  request.setData(await post(`/teams/${team.id}/join`))
                  await refresh()
                }}
              >
                Вступить
              </ActionButton>
            )}
            {isMember && !isOwner && (
              <ConfirmButton
                title="Выйти из команды?"
                text="Набранные командой очки останутся у неё."
                confirm="Выйти"
                action={async () => {
                  await post('/teams/leave')
                  await Promise.all([refresh(), request.reload()])
                }}
              >
                Выйти из команды
              </ConfirmButton>
            )}
            {isOwner && (
              <ConfirmButton
                title="Распустить команду?"
                text="Командные очки пропадут. Личные очки участников останутся."
                confirm="Распустить"
                action={async () => {
                  await del(`/teams/${team.id}`)
                  navigate('/teams', { replace: true })
                  await refresh()
                }}
              >
                Распустить команду
              </ConfirmButton>
            )}
          </main>
        )
      }}
    </Loaded>
  )
}
