import { useState } from 'react'
import { PROVIDERS, useSettings } from '../settings'

export default function SettingsPage() {
  const { provider, setProvider, apiKey, setApiKey } = useSettings()
  const [show, setShow] = useState(false)

  return (
    <>
      <div className="greeting">
        <h2>Model settings</h2>
        <p>Enter your own API key, or leave it empty to use the server key from .env.</p>
      </div>

      <div className="card" style={{ maxWidth: 560 }}>
        <div className="form-row">
          <label htmlFor="provider">Provider</label>
          <select id="provider" className="inset" value={provider} onChange={(e) => setProvider(e.target.value)}>
            {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          {provider === 'ollama' && <p className="hint">Ollama runs locally and needs no key.</p>}
        </div>

        <div className="form-row">
          <label htmlFor="key">API key</label>
          <input
            id="key" className="inset mono" type={show ? 'text' : 'password'} value={apiKey}
            onChange={(e) => setApiKey(e.target.value.trim())} autoComplete="off" spellCheck="false"
            placeholder="gsk_..."
          />
          <p className="hint">The key stays in this browser session only. It is never stored in the database, logs or sandbox.</p>
        </div>

        <div style={{ display: 'flex', gap: 12 }}>
          <button type="button" className="btn" onClick={() => setShow((s) => !s)}>{show ? 'Hide' : 'Show'} key</button>
          <button type="button" className="btn" onClick={() => setApiKey('')} disabled={!apiKey}>Clear</button>
        </div>
      </div>
    </>
  )
}
