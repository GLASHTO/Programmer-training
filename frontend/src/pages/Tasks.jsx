import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useApi } from '../api.js'
import { Loaded, Tabs } from '../components/ui.jsx'
import { duration } from '../format.js'

const FILTERS = { all: 'Все', open: 'Нерешённые', solved: 'Решённые' }

function Status({ task }) {
  if (task.solved) return <span className="good">Решена</span>
  if (task.attempted) return <span className="warn">Есть попытки</span>
  return <span className="muted">Не начата</span>
}

function TaskTable({ tasks }) {
  const [filter, setFilter] = useState('all')
  const [query, setQuery] = useState('')
  const needle = query.trim().toLowerCase()
  const shown = tasks.filter(
    (t) =>
      (filter === 'all' || t.solved === (filter === 'solved')) && t.title.toLowerCase().includes(needle),
  )
  return (
    <>
      <div className="toolbar">
        <Tabs value={filter} onChange={setFilter} options={FILTERS} label="Какие задачи показать" />
        <input
          type="search"
          aria-label="Поиск по названию"
          placeholder="Поиск по названию"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>
      {shown.length ? (
        <ul className="list">
          {shown.map((task) => (
            <li key={task.id}>
              <Link to={`/tasks/${task.id}`} className="task-row">
                <span className="task-score num">{task.task_score}</span>
                <span className="task-title">{task.title}</span>
                <Status task={task} />
                <span className="muted hide-narrow">≈ {duration(task.task_time)}</span>
                <span className="muted hide-narrow">Решили: {task.solved_by}</span>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="empty">{tasks.length ? 'Под этот фильтр ничего не подошло.' : 'Задач пока нет.'}</p>
      )}
    </>
  )
}

export default function Tasks() {
  const request = useApi('/tasks')
  return (
    <main className="page">
      <h1>Задачи</h1>
      <Loaded request={request}>{(tasks) => <TaskTable tasks={tasks} />}</Loaded>
    </main>
  )
}
