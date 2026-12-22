import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <main className="page empty">
      <h1>Такой страницы нет</h1>
      <p>Возможно, ссылка устарела.</p>
      <Link className="btn" to="/">
        На главную
      </Link>
    </main>
  )
}
