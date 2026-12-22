import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { post, useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import { Loaded, Tabs } from '../components/ui.jsx'
import Workbench from '../components/Workbench.jsx'
import { dateTime, duration, points } from '../format.js'

const VIEWS = { task: 'Условие', history: 'Мои попытки' }

function History({ taskId }) {
  const request = useApi(`/tasks/${taskId}/submissions`)
  return (
    <Loaded request={request}>
      {(items) =>
        items.length ? (
          <ul className="history">
            {items.map((item) => (
              <li key={item.id}>
                <details>
                  <summary>
                    <span className={item.status ? 'good' : 'bad'}>{item.status ? 'Верно' : 'Неверно'}</span>{' '}
                    <span className="muted">{item.created_at && dateTime(item.created_at)}</span>
                  </summary>
                  <pre>{item.code}</pre>
                </details>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">Попыток пока не было.</p>
        )
      }
    </Loaded>
  )
}

function Task({ task, reload }) {
  const { user } = useAuth()
  const [view, setView] = useState('task')

  const submit = async (code) => {
    const r = await post('/games/submit', { task_id: task.id, code })
    reload()
    let title = 'Ответ не совпал с ожидаемым'
    if (r.correct) title = r.already_solved ? 'Верно. Очки за эту задачу уже начислены' : `Верно! +${points(r.awarded_points)}`
    else if (!r.success) title = 'Программа не завершилась успешно'
    return { kind: r.correct ? 'good' : 'bad', title, output: r.output, error: r.error }
  }

  return (
    <main className="solve">
      <section className="statement">
        <Link to="/tasks">Все задачи</Link>
        <h1>{task.title}</h1>
        <p className="muted">
          {points(task.task_score)}, примерно {duration(task.task_time)}, решили: {task.solved_by}
        </p>
        <Tabs value={view} onChange={setView} options={VIEWS} label="Раздел задачи" />
        {view === 'task' ? <div className="description">{task.description}</div> : <History taskId={task.id} />}
      </section>
      <Workbench
        draftKey={`draft:${user.id}:task:${task.id}`}
        onSubmit={submit}
        footer={
          task.solved &&
          (task.next_task_id ? (
            <Link className="btn signal" to={`/tasks/${task.next_task_id}`}>
              Следующая задача
            </Link>
          ) : (
            <p className="good">Все задачи решены. Отличная работа!</p>
          ))
        }
      />
    </main>
  )
}

export default function Solve() {
  const { id } = useParams()
  const request = useApi(`/tasks/${id}`)
  return (
    <Loaded request={request}>{(task) => <Task key={task.id} task={task} reload={request.reload} />}</Loaded>
  )
}
