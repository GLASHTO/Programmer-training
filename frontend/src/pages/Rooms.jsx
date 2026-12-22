import { Link } from 'react-router-dom'

import { useApi } from '../api.js'
import JoinForm from '../components/JoinForm.jsx'
import { Loaded } from '../components/ui.jsx'
import { dateTime, membersCount, tasksCount } from '../format.js'

const STATUS = {
  waiting: ['Ждёт старта', 'warn'],
  active: ['Идёт', 'good'],
  finished: ['Завершена', 'muted'],
}

export default function Rooms() {
  const request = useApi('/rooms')
  return (
    <main className="page">
      <h1>Гонки</h1>
      <p className="lead">
        Все получают одни и те же задачи в одном порядке. Побеждает тот, кто первым решит последнюю.
      </p>
      <div className="columns">
        <section>
          <h2>Участвовать</h2>
          <JoinForm />
        </section>
        <section>
          <h2>Организовать</h2>
          <p>Выберите задачи и время, а потом раздайте код участникам.</p>
          <Link className="btn" to="/rooms/new">
            Создать комнату
          </Link>
        </section>
      </div>
      <h2>Мои комнаты</h2>
      <Loaded request={request}>
        {(rooms) =>
          rooms.length ? (
            <ul className="list">
              {rooms.map((room) => {
                const [text, tone] = STATUS[room.status]
                return (
                  <li key={room.id}>
                    <Link to={`/rooms/${room.id}`} className="room-row">
                      <b className="num room-code">{room.code}</b>
                      <span className={tone}>{text}</span>
                      <span>{room.is_host ? 'Вы организатор' : 'Вы участник'}</span>
                      <span className="muted">
                        {tasksCount(room.tasks_count)}, {membersCount(room.participants_count)}
                      </span>
                      <span className="muted hide-narrow">{dateTime(room.created_at)}</span>
                    </Link>
                  </li>
                )
              })}
            </ul>
          ) : (
            <p className="empty">Вы ещё не участвовали в гонках.</p>
          )
        }
      </Loaded>
    </main>
  )
}
