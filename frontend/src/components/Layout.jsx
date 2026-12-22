import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '../auth.jsx'

const NAV = [
  ['/tasks', 'Задачи'],
  ['/rooms', 'Гонки'],
  ['/rating', 'Рейтинг'],
  ['/teams', 'Команды'],
]

function isDark() {
  const chosen = document.documentElement.dataset.theme
  return chosen ? chosen === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches
}

function ThemeButton() {
  const [dark, setDark] = useState(isDark)
  const toggle = () => {
    const theme = dark ? 'light' : 'dark'
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
    setDark(!dark)
  }
  const label = dark ? 'Включить светлую тему' : 'Включить тёмную тему'
  return (
    <button type="button" className="icon-btn" onClick={toggle} aria-label={label} title={label}>
      <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">
        <circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" strokeWidth="1.8" />
        <path d="M10 3a7 7 0 0 1 0 14z" fill="currentColor" />
      </svg>
    </button>
  )
}

export default function Layout() {
  const { user, logout } = useAuth()
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <img src="/favicon.svg" alt="" width="28" height="28" />
          <span>Code Battle Arena</span>
        </Link>
        <nav aria-label="Разделы">
          {NAV.map(([to, text]) => (
            <NavLink key={to} to={to}>
              {text}
            </NavLink>
          ))}
        </nav>
        <div className="account">
          {user.is_admin && (
            <a className="hide-narrow" href="/admin">
              Админка
            </a>
          )}
          <NavLink to={`/users/${user.id}`}>{user.username}</NavLink>
          <ThemeButton />
          <button type="button" className="icon-btn" onClick={logout} aria-label="Выйти" title="Выйти">
            <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">
              <path
                d="M8 3H4v14h4M9 10h8m-3-3 3 3-3 3"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
              />
            </svg>
          </button>
        </div>
      </header>
      <Outlet />
    </>
  )
}
