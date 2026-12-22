import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import { Loaded, Tabs } from '../components/ui.jsx'
import { membersCount } from '../format.js'

const KINDS = { users: 'Игроки', teams: 'Команды' }

export default function Rating() {
  const { user } = useAuth()
  const [kind, setKind] = useState('users')
  const request = useApi(`/leaderboard/${kind}`)
  const rows = (data) =>
    kind === 'users'
      ? data.map((r) => ({ ...r, id: r.user_id, name: r.username, note: r.team_name, me: r.user_id === user.id }))
      : data.map((r) => ({
          ...r,
          id: r.team_id,
          name: r.team_name,
          note: membersCount(r.members_count),
          me: r.team_id === user.team_id,
        }))

  return (
    <main className="page">
      <h1>Рейтинг</h1>
      <Tabs value={kind} onChange={setKind} options={KINDS} label="Чей рейтинг" />
      <Loaded request={request}>
        {(data) => {
          const list = rows(data)
          const best = list[0]?.score || 1
          return list.length ? (
            <ol className="rating">
              {list.map((row) => (
                <li key={row.id} className={row.me ? 'me' : undefined}>
                  <span className={row.rank <= 3 && row.score ? 'bib' : 'bib plain'}>{row.rank}</span>
                  <span className="rating-name">
                    <Link to={`/${kind}/${row.id}`}>{row.name}</Link>
                    {row.note && <small className="muted">{row.note}</small>}
                  </span>
                  <span className="rating-bar" aria-hidden="true">
                    <i style={{ width: `${(row.score / best) * 100}%` }} />
                  </span>
                  <b className="num">{row.score}</b>
                </li>
              ))}
            </ol>
          ) : (
            <p className="empty">Команд пока нет.</p>
          )
        }}
      </Loaded>
    </main>
  )
}
