// The API key lasts for this session only: sessionStorage is cleared when the tab closes.
// It is sent to the backend with a request and never stored in the database or logs.
import { createContext, useContext, useEffect, useState } from 'react'

const Ctx = createContext(null)
export const PROVIDERS = ['groq', 'gemini', 'ollama']

const read = (k, d) => {
  try { return sessionStorage.getItem(k) ?? d } catch { return d }
}
const write = (k, v) => {
  try { v ? sessionStorage.setItem(k, v) : sessionStorage.removeItem(k) } catch { /* private mode */ }
}

export function SettingsProvider({ children }) {
  const [provider, setProvider] = useState(() => read('kasauti.provider', 'groq'))
  const [apiKey, setApiKey] = useState(() => read('kasauti.apiKey', ''))

  useEffect(() => write('kasauti.provider', provider), [provider])
  useEffect(() => write('kasauti.apiKey', apiKey), [apiKey])

  return <Ctx.Provider value={{ provider, setProvider, apiKey, setApiKey }}>{children}</Ctx.Provider>
}

export const useSettings = () => useContext(Ctx)
