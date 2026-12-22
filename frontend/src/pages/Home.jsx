import { Link } from 'react-router-dom'

import { useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import JoinForm from '../components/JoinForm.jsx'
import { Loaded } from '../components/ui.jsx'
import { duration, points, tasksCount } from '../format.js'

function Hero({ tasks }) {
  const solved = tasks.filter((t) => t.solved).length
  const next = tasks.find((t) => !t.solved)
  return (
    <section className="hero">
      <div className="hero-in">
        {next ? (
          <>
            <p>{solved ? 'Следующая задача' : 'Первая задача'}</p>
            <h1>{next.title}</h1>
            <div className="row">
              <Link className="btn signal" to={`/tasks/${next.id}`}>
                Решать
              </Link>
              <span>
                {points(next.task_score)}, примерно {duration(next.task_time)}
              </span>
            </div>
          </>
        ) : (
          <>
            <h1>{tasks.length ? 'Все задачи решены' : 'Задач пока нет'}</h1>
            <p>{tasks.length ? 'Самое время устроить гонку.' : 'Они появятся здесь, когда их добавит администратор.'}</p>
          </>
        )}
      </div>
      {tasks.length > 0 && (
        <div className="hero-lane" style={{ '--done': solved / tasks.length, '--total': tasks.length }}>
          <span className="bib">{solved}</span>
          <span className="hero-count">
            {solved} из {tasksCount(tasks.length)}
          </span>
        </div>
      )}
    </section>
  )
}

export default function Home() {
  const { user } = useAuth()
  const tasks = useApi('/tasks')
  const leaders = useApi('/leaderboard/users?limit=5')

  return (
    <main>
      <Loaded request={tasks}>{(data) => <Hero tasks={data} />}</Loaded>
      <div className="page columns">
        <section>
          <h2>Войти в гонку</h2>
          <p className="muted">Код комнаты даст организатор.</p>
          <JoinForm />
          <p>
            Или <Link to="/rooms/new">соберите свою комнату</Link> и позовите других.
          </p>
        </section>
        <section>
          <h2>Лидеры</h2>
          <Loaded request={leaders}>
            {(data) => (
              <ol className="mini-rating">
                {data.map((row) => (
                  <li key={row.user_id} className={row.user_id === user.id ? 'me' : undefined}>
                    <b className="num">{row.rank}</b>
                    <Link to={`/users/${row.user_id}`}>{row.username}</Link>
                    <span className="num">{row.score}</span>
                  </li>
                ))}
              </ol>
            )}
          </Loaded>
          <Link to="/rating">Весь рейтинг</Link>
        </section>
      </div>
    </main>
  )
}
