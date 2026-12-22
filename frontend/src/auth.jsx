import { createContext, use, useCallback, useEffect, useMemo, useState } from 'react'

import { api, getToken, post, setToken } from './api.js'

const AuthContext = createContext(null)
export const useAuth = () => use(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState(getToken() ? 'loading' : 'ready')

  const refresh = useCallback(async () => {
    try {
      setUser(await api('/auth/me'))
      setStatus('ready')
    } catch (error) {
      // Просроченный токен — на вход; сервер недоступен — предлагаем повторить
      setStatus(error.status === 401 ? 'ready' : 'offline')
    }
  }, [])

  const logout = useCallback(() => {
    setToken(null)
    setUser(null)
    setStatus('ready')
  }, [])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- состояние меняется после ответа сервера
    if (getToken()) refresh()
    window.addEventListener('session-expired', logout)
    return () => window.removeEventListener('session-expired', logout)
  }, [refresh, logout])

  const value = useMemo(() => {
    const enter = (path) => async (username, password) => {
      const data = await post(path, { username, password })
      setToken(data.access_token)
      setUser(data.user)
      setStatus('ready')
    }
    return { user, status, refresh, logout, login: enter('/auth/login'), register: enter('/auth/register') }
  }, [user, status, refresh, logout])

  return <AuthContext value={value}>{children}</AuthContext>
}
