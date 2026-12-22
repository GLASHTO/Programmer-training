import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const backend = process.env.BACKEND_URL ?? 'http://localhost:8000'
// Всё идёт через один адрес: работает и с телефона в той же сети, и без настройки CORS
const proxy = {
  '/api': { target: backend, ws: true },
  '/admin': { target: backend },
}

export default defineConfig({
  plugins: [react()],
  server: { port: 3000, host: true, proxy },
  preview: { port: 3000, host: true, proxy },
})
