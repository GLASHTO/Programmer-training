import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { post } from '../api.js'
import { Loading } from '../components/ui.jsx'

/** Ссылка-приглашение: сразу добавляет в комнату. */
export default function Join() {
  const { code } = useParams()
  const navigate = useNavigate()
  const [error, setError] = useState(null)

  useEffect(() => {
    let active = true
    post('/rooms/join', { code }).then(
      (room) => active && navigate(`/rooms/${room.id}`, { replace: true }),
      (e) => active && setError(e.message),
    )
    return () => {
      active = false
    }
  }, [code, navigate])

  if (!error) return <Loading />
  return (
    <main className="page empty">
      <h1>Войти не получилось</h1>
      <p>{error}</p>
      <Link className="btn" to="/rooms">
        К гонкам
      </Link>
    </main>
  )
}
