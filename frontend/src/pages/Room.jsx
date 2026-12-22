import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'

import { getToken, post, useApi } from '../api.js'
import { useAuth } from '../auth.jsx'
import Track from '../components/Track.jsx'
import { ActionButton, ConfirmButton, Loaded } from '../components/ui.jsx'
import Workbench from '../components/Workbench.jsx'
import { clock, duration, points, tasksCount } from '../format.js'
import { useToast } from '../toast.jsx'

/** Держит сокет комнаты и переподключается при обрыве. */
function useRoomEvents(roomId, onChange) {
  const toast = useToast()
  const [connected, setConnected] = useState(true)

  useEffect(() => {
    let socket
    let timer
    let attempt = 0
    let closed = false

    const connect = () => {
      const protocol = location.protocol === 'https:' ? 'wss' : 'ws'
      socket = new WebSocket(`${protocol}://${location.host}/api/v1/rooms/${roomId}/ws`)
      socket.onopen = () => socket.send(JSON.stringify({ token: getToken() }))
      socket.onmessage = ({ data }) => {
        attempt = 0
        setConnected(true)
        const { message } = JSON.parse(data)
        if (message) toast(message)
        onChange()
      }
      socket.onclose = ({ code }) => {
        if (closed) return
        setConnected(false)
        if (code !== 1008) timer = setTimeout(connect, Math.min(1000 * 2 ** attempt++, 10_000))
      }
    }
    connect()
    return () => {
      closed = true
      clearTimeout(timer)
      socket.close()
    }
  }, [roomId, onChange, toast])

  return connected
}

function Countdown({ seconds, onEnd }) {
  // Отсчитываем от местных часов: сервер прислал остаток, а не время окончания
  const [deadline] = useState(() => Date.now() + seconds * 1000)
  const [left, setLeft] = useState(seconds)

  useEffect(() => {
    const timer = setInterval(() => {
      const rest = (deadline - Date.now()) / 1000
      setLeft(rest)
      if (rest <= 0) {
        clearInterval(timer)
        setTimeout(onEnd, 300)
      }
    }, 250)
    return () => clearInterval(timer)
  }, [deadline, onEnd])

  return (
    <span className={left < 60 ? 'num timer hot' : 'num timer'} role="timer">
      {clock(left)}
    </span>
  )
}

async function copy(text) {
  if (navigator.clipboard) return navigator.clipboard.writeText(text)
  // По http из локальной сети clipboard API недоступен
  const area = document.createElement('textarea')
  area.value = text
  document.body.append(area)
  area.select()
  const done = document.execCommand('copy')
  area.remove()
  if (!done) throw new Error('Не удалось скопировать. Продиктуйте код.')
}

function Lobby({ room, isHost, setRoom }) {
  const toast = useToast()
  const act = (path, body) => async () => setRoom(await post(path, body))
  return (
    <div className="lobby">
      <p>Код комнаты</p>
      <h1 className="num">{room.code}</h1>
      <p>
        {tasksCount(room.tasks_count)},{' '}
        {room.time_limit_seconds ? duration(room.time_limit_seconds) : 'без ограничения по времени'}.
        Организатор: {room.host_name}.
      </p>
      <div className="row">
        {isHost ? (
          <ActionButton
            className="btn signal"
            disabled={!room.racers.length}
            action={act(`/rooms/${room.id}/start`)}
          >
            Дать старт
          </ActionButton>
        ) : (
          <p>Ждём, когда организатор даст старт.</p>
        )}
        <ActionButton
          className="btn ghost"
          action={async () => {
            await copy(`${location.origin}/join/${room.code}`)
            toast('Ссылка скопирована')
          }}
        >
          Скопировать приглашение
        </ActionButton>
        {isHost && !room.is_participant && (
          <ActionButton className="btn ghost" action={act('/rooms/join', { code: room.code })}>
            Участвовать самому
          </ActionButton>
        )}
      </div>
    </div>
  )
}

function Results({ room }) {
  const [winner] = room.racers
  return (
    <div className="lobby">
      <p>Гонка {room.code} завершена</p>
      <h1>{winner?.score ? `Победа: ${winner.username}` : 'Никто не сдал ни одной задачи'}</h1>
      {winner?.score > 0 && (
        <p>
          {points(winner.score)}, сдано {winner.completed} из {room.tasks_count}
        </p>
      )}
    </div>
  )
}

function RaceTask({ room, reload }) {
  const { user } = useAuth()
  const task = room.current_task
  const submit = async (code) => {
    const r = await post(`/rooms/${room.id}/submit`, { task_id: task.id, code })
    if (r.correct) reload()
    return {
      kind: r.correct ? 'good' : 'bad',
      title: r.correct
        ? `Верно! +${points(r.awarded_points)}`
        : r.success
          ? 'Ответ не совпал с ожидаемым'
          : 'Программа не завершилась успешно',
      output: r.output,
      error: r.error,
    }
  }
  return (
    <div className="solve">
      <section className="statement">
        <h2>{task.title}</h2>
        <p className="muted">{points(task.task_score)}</p>
        <div className="description">{task.description}</div>
      </section>
      <Workbench draftKey={`draft:${user.id}:room:${room.id}:${task.id}`} onSubmit={submit} />
    </div>
  )
}

function RoomView({ room, request }) {
  const { user } = useAuth()
  const { reload, setData } = request
  const connected = useRoomEvents(room.id, reload)
  const isHost = room.host_id === user.id
  const active = room.status === 'active'

  return (
    <main className="room">
      <section className="arena">
        {!connected && (
          <p className="offline" role="status">
            Связь прервалась, переподключаемся…
          </p>
        )}
        {room.status === 'waiting' && <Lobby room={room} isHost={isHost} setRoom={setData} />}
        {room.status === 'finished' && <Results room={room} />}
        {active && (
          <div className="race-bar">
            <span className="num room-code">{room.code}</span>
            {room.remaining_seconds !== null && (
              <Countdown key={room.remaining_seconds} seconds={room.remaining_seconds} onEnd={reload} />
            )}
            {isHost && (
              <ConfirmButton
                className="btn ghost"
                title="Завершить гонку?"
                text="Участники больше не смогут сдавать задачи, результаты зафиксируются."
                confirm="Завершить"
                action={async () => setData(await post(`/rooms/${room.id}/finish`))}
              >
                Завершить
              </ConfirmButton>
            )}
          </div>
        )}
        {room.racers.length ? (
          <Track
            racers={room.racers}
            total={room.tasks_count}
            meId={user.id}
            showOnline={room.status !== 'finished'}
          />
        ) : (
          <p className="track-empty">Дорожки пока свободны. Участники появятся здесь, как только введут код.</p>
        )}
      </section>
      {room.current_task && <RaceTask key={room.current_task.id} room={room} reload={reload} />}
    </main>
  )
}

export default function Room() {
  const { id } = useParams()
  const request = useApi(`/rooms/${id}`)
  return (
    <Loaded key={id} request={request}>
      {(room) => <RoomView room={room} request={request} />}
    </Loaded>
  )
}
