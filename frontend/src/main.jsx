import '@fontsource/sofia-sans-extra-condensed/700.css'
import '@fontsource/sofia-sans-extra-condensed/800.css'
import '@fontsource-variable/golos-text'
import '@fontsource-variable/jetbrains-mono'
import './styles.css'

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'

import App from './App.jsx'
import { AuthProvider } from './auth.jsx'
import { ToastProvider } from './toast.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
)
