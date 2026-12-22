import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { post } from '../api.js'

export default function JoinForm() {
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [error, setError] = useState('')

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    try {
      const room = await post('/rooms/join', { code })
      navigate(`/rooms/${room.id}`)
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <form onSubmit={submit} className="join">
      <input
        aria-label="Код комнаты"
        placeholder="Код комнаты"
        value={code}
        onChange={(e) => setCode(e.target.value.toUpperCase())}
        maxLength={10}
        autoComplete="off"
        required
      />
      <button className="btn primary">Войти</button>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}
