export function plural(n, one, few, many) {
  const tens = n % 100
  const ones = n % 10
  const word =
    tens > 10 && tens < 20 ? many : ones === 1 ? one : ones > 1 && ones < 5 ? few : many
  return `${n.toLocaleString('ru')} ${word}`
}

export const points = (n) => plural(n, 'очко', 'очка', 'очков')
export const tasksCount = (n) => plural(n, 'задача', 'задачи', 'задач')
export const membersCount = (n) => plural(n, 'участник', 'участника', 'участников')

export function clock(seconds) {
  const s = Math.max(0, Math.ceil(seconds))
  const pad = (n) => String(n).padStart(2, '0')
  const h = Math.floor(s / 3600)
  return `${h ? `${h}:` : ''}${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`
}

export const duration = (seconds) =>
  seconds < 60 ? `${seconds} с` : `${Math.round(seconds / 60)} мин`

export const dateTime = (iso) =>
  new Date(iso).toLocaleString('ru', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
