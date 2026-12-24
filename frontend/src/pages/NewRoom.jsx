import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { post, useApi } from '../api.js'
import { ActionButton, Loaded } from '../components/ui.jsx'
import { duration, points, tasksCount } from '../format.js'

const LIMITS = [0, 10, 15, 20, 30, 45, 60, 90, 120]
const MAX_TASKS = 30

const normalize = (text) => text.toLowerCase().replaceAll('ё', 'е')

function Builder({ tasks }) {
  const navigate = useNavigate()
  const [chosen, setChosen] = useState([])
  const [minutes, setMinutes] = useState(30)
  const [query, setQuery] = useState('')
  const words = normalize(query).split(/\s+/).filter(Boolean)
  const shown = tasks.filter((t) => words.every((word) => normalize(t.title).includes(word)))
  const picked = chosen.map((id) => tasks.find((t) => t.id === id))
  const total = (key) => picked.reduce((sum, t) => sum + t[key], 0)

  const toggle = (id) =>
    setChosen((ids) => (ids.includes(id) ? ids.filter((i) => i !== id) : [...ids, id]))
  const moveUp = (index) =>
    setChosen((ids) => {
      const next = [...ids]
      ;[next[index - 1], next[index]] = [next[index], next[index - 1]]
      return next
    })
  const create = async () => {
    const room = await post('/rooms', { task_ids: chosen, time_limit_seconds: minutes * 60 })
    navigate(`/rooms/${room.id}`)
  }

  return (
    <div className="columns">
      <section>
        <h2>Задачи</h2>
        <input
          type="search"
          aria-label="Поиск по названию"
          placeholder="Поиск по названию"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <ul className="list picker">
          {shown.map((task) => (
            <li key={task.id}>
              <label>
                <input
                  type="checkbox"
                  checked={chosen.includes(task.id)}
                  disabled={!chosen.includes(task.id) && chosen.length >= MAX_TASKS}
                  onChange={() => toggle(task.id)}
                />
                <span className="task-title">{task.title}</span>
                <span className="num">{task.task_score}</span>
              </label>
            </li>
          ))}
        </ul>
        {!shown.length && (
          <p className="muted" role="status">
            {tasks.length ? 'Ничего не нашлось. Попробуйте другое название.' : 'Задач пока нет.'}
          </p>
        )}
      </section>
      <section className="sticky">
        <h2>Порядок в гонке</h2>
        {picked.length ? (
          <>
            <ol className="order">
              {picked.map((task, index) => (
                <li key={task.id}>
                  <span className="bib small">{index + 1}</span>
                  <span>{task.title}</span>
                  <button
                    type="button"
                    className="icon-btn"
                    disabled={index === 0}
                    onClick={() => moveUp(index)}
                    aria-label={`Поднять выше: ${task.title}`}
                  >
                    ↑
                  </button>
                </li>
              ))}
            </ol>
            <p className="muted">
              {tasksCount(picked.length)}, {points(total('task_score'))}, примерно {duration(total('task_time'))}
            </p>
          </>
        ) : (
          <p className="muted">Отметьте задачи в списке. Они пойдут в том порядке, в котором вы их выберете.</p>
        )}
        <label>
          Ограничение по времени
          <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))}>
            {LIMITS.map((m) => (
              <option key={m} value={m}>
                {m ? `${m} минут` : 'Без ограничения'}
              </option>
            ))}
          </select>
        </label>
        <ActionButton className="btn primary" action={create} disabled={!chosen.length}>
          Создать комнату
        </ActionButton>
      </section>
    </div>
  )
}

export default function NewRoom() {
  const request = useApi('/tasks')
  return (
    <main className="page">
      <h1>Новая комната</h1>
      <Loaded request={request}>{(tasks) => <Builder tasks={tasks} />}</Loaded>
    </main>
  )
}
