import { useCallback, useEffect, useRef, useState } from 'react'

const TOKEN_KEY = 'token'
export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (token) =>
  token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY)

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

const FIELD_NAMES = {
  username: 'Имя',
  password: 'Пароль',
  new_password: 'Новый пароль',
  team_name: 'Название',
  code: 'Код',
}

function describe(detail) {
  if (typeof detail === 'string') return detail
  // 422 от FastAPI: берём первую ошибку и переводим частые случаи
  const { type, loc, ctx } = detail?.[0] ?? {}
  const field = FIELD_NAMES[loc?.at(-1)] ?? 'Поле'
  if (type === 'string_too_short') return `${field}: не короче ${ctx.min_length} симв.`
  if (type === 'string_too_long') return `${field}: не длиннее ${ctx.max_length} симв.`
  if (type === 'string_pattern_mismatch')
    return `${field}: только буквы, цифры, точка, дефис и подчёркивание`
  return 'Проверьте введённые данные'
}

export async function api(path, { method = 'GET', body } = {}) {
  const token = getToken()
  let response
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: {
        ...(body && { 'Content-Type': 'application/json' }),
        ...(token && { Authorization: `Bearer ${token}` }),
      },
      body: body && JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Нет связи с сервером. Проверьте подключение.', 0)
  }
  if (response.ok) return response.status === 204 ? null : response.json()

  const data = await response.json().catch(() => null)
  if (response.status === 401 && token && path !== '/auth/login') {
    window.dispatchEvent(new Event('session-expired'))
  }
  throw new ApiError(
    data?.detail ? describe(data.detail) : 'Сервер не отвечает. Попробуйте ещё раз чуть позже.',
    response.status,
  )
}

export const post = (path, body) => api(path, { method: 'POST', body })
export const put = (path, body) => api(path, { method: 'PUT', body })
export const del = (path) => api(path, { method: 'DELETE' })

/** Загружает данные по адресу; устаревшие ответы отбрасывает. */
export function useApi(path) {
  const [state, setState] = useState({ path: null, data: null, error: null })
  const latest = useRef(0)

  const reload = useCallback(async () => {
    const request = ++latest.current
    try {
      const data = await api(path)
      if (request === latest.current) setState({ path, data, error: null })
    } catch (error) {
      if (request === latest.current)
        setState((s) => ({ path, data: s.path === path ? s.data : null, error }))
    }
  }, [path])

  const setData = useCallback(
    (data) => {
      latest.current++
      setState({ path, data, error: null })
    },
    [path],
  )

  useEffect(() => {
    reload()
    return () => {
      // eslint-disable-next-line react-hooks/exhaustive-deps -- это счётчик, а не DOM-узел
      latest.current++
    }
  }, [reload])

  const current = state.path === path
  return { data: current ? state.data : null, error: current ? state.error : null, reload, setData }
}
