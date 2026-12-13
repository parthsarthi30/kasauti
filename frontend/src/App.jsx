import { useEffect, useState } from 'react'
import { HashRouter, Route, Routes, useLocation } from 'react-router-dom'
import { Header, Rail } from './components'
import NewRunPage from './pages/NewRunPage'
import RunPage from './pages/RunPage'
import RunsPage from './pages/RunsPage'
import SettingsPage from './pages/SettingsPage'
import { SettingsProvider } from './settings'
import './styles.css'

function initialTheme() {
  try {
    const saved = localStorage.getItem('kasauti.theme')
    if (saved === 'light' || saved === 'dark') return saved
  } catch { /* storage blocked */ }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

const TITLES = { '/': 'All Runs', '/new': 'New Run', '/settings': 'Settings' }

function Shell() {
  const [theme, setTheme] = useState(initialTheme)
  const { pathname } = useLocation()
  const title = pathname.startsWith('/runs/') ? 'Run Report' : TITLES[pathname] ?? 'Kasauti'

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem('kasauti.theme', theme) } catch { /* ignore */ }
  }, [theme])

  return (
    <div className="app">
      <Rail />
      <main className="main">
        <Header title={title} theme={theme} setTheme={setTheme} />
        <Routes>
          <Route path="/" element={<RunsPage />} />
          <Route path="/new" element={<NewRunPage />} />
          <Route path="/runs/:id" element={<RunPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<p className="empty">Page not found.</p>} />
        </Routes>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <SettingsProvider>
      <HashRouter>
        <Shell />
      </HashRouter>
    </SettingsProvider>
  )
}
