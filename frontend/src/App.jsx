import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'

import { useAuth } from './auth.jsx'
import Layout from './components/Layout.jsx'
import { Loading } from './components/ui.jsx'
import AuthPage from './pages/AuthPage.jsx'
import Home from './pages/Home.jsx'
import Join from './pages/Join.jsx'
import NewRoom from './pages/NewRoom.jsx'
import NotFound from './pages/NotFound.jsx'
import Profile from './pages/Profile.jsx'
import Rating from './pages/Rating.jsx'
import Rooms from './pages/Rooms.jsx'
import Tasks from './pages/Tasks.jsx'
import Team from './pages/Team.jsx'
import Teams from './pages/Teams.jsx'

// Редактор кода тяжёлый — грузим его только там, где он нужен
const Solve = lazy(() => import('./pages/Solve.jsx'))
const Room = lazy(() => import('./pages/Room.jsx'))

export default function App() {
  const { user, status, refresh } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <Loading />
  if (status === 'offline') {
    return (
      <main className="page empty">
        <h1>Сервер не отвечает</h1>
        <p>Похоже, бэкенд не запущен или пропала сеть.</p>
        <button className="btn primary" onClick={refresh}>
          Попробовать снова
        </button>
      </main>
    )
  }
  if (!user) {
    return (
      <Routes>
        <Route path="/login" element={<AuthPage key="login" mode="login" />} />
        <Route path="/register" element={<AuthPage key="register" mode="register" />} />
        <Route path="*" element={<Navigate to="/login" replace state={{ from: location.pathname }} />} />
      </Routes>
    )
  }

  return (
    <Suspense fallback={<Loading />}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="tasks" element={<Tasks />} />
          <Route path="tasks/:id" element={<Solve />} />
          <Route path="rooms" element={<Rooms />} />
          <Route path="rooms/new" element={<NewRoom />} />
          <Route path="rooms/:id" element={<Room />} />
          <Route path="join/:code" element={<Join />} />
          <Route path="rating" element={<Rating />} />
          <Route path="teams" element={<Teams />} />
          <Route path="teams/:id" element={<Team />} />
          <Route path="users/:id" element={<Profile />} />
          {['login', 'register'].map((path) => (
            <Route key={path} path={path} element={<Navigate to={location.state?.from ?? '/'} replace />} />
          ))}
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </Suspense>
  )
}
