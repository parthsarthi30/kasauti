import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { draftSpec, startRun } from '../api'
import { useSettings } from '../settings'

export default function NewRunPage() {
  const nav = useNavigate()
  const { provider, apiKey } = useSettings()
  const [mode, setMode] = useState('generate')
  const [spec, setSpec] = useState('')
  const [code, setCode] = useState('')
  const [filename, setFilename] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const ready = spec.trim() && (mode === 'generate' || code.trim())

  function onFile(e) {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.name.endsWith('.py')) { setError('Please upload a .py file.'); return }
    setError('')
    setFilename(file.name)
    const reader = new FileReader()
    reader.onload = () => setCode(String(reader.result))
    reader.readAsText(file)
  }

  async function draft() {
    setBusy(true)
    setError('')
    try {
      setSpec(await draftSpec({ code, provider, apiKey }))
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const id = await startRun({ mode, spec, code, filename, provider, apiKey })
      nav(`/runs/${id}`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <div className="greeting">
        <h2>Start a run</h2>
        <p>Generate new code, or evaluate your existing code.</p>
      </div>

      <div className="card">
        <div className="form-row">
          <div className="segment" role="group" aria-label="Mode">
            <button type="button" aria-pressed={mode === 'generate'} onClick={() => setMode('generate')}>Generate code</button>
            <button type="button" aria-pressed={mode === 'evaluate'} onClick={() => setMode('evaluate')}>Evaluate my code</button>
          </div>
        </div>

        {mode === 'evaluate' && (
          <div className="form-row">
            <label htmlFor="file">Python file</label>
            <input id="file" type="file" accept=".py" className="inset" onChange={onFile} />
            <p className="hint">{filename ? `Loaded: ${filename}` : 'Or paste your code below.'} Tests run your code inside an isolated sandbox.</p>
            <textarea
              className="inset mono" style={{ marginTop: 10 }} aria-label="Code" value={code}
              onChange={(e) => setCode(e.target.value)} placeholder="def my_function(...): ..."
            />
          </div>
        )}

        <div className="form-row">
          <label htmlFor="spec">
            Specification
          </label>
          <textarea
            id="spec" className="inset" value={spec} onChange={(e) => setSpec(e.target.value)}
            placeholder={'Describe the task, function signature, constraints and at least one example.\n\nExample: Write second_largest(nums: list[int]) -> int | None ...'}
          />
          {mode === 'evaluate' && (
            <>
              <p className="hint">No specification? Draft one from your code, then check it: a draft repeats any mistake the code has.</p>
              <button type="button" className="btn" onClick={draft} disabled={!code.trim() || busy}>Draft from code</button>
            </>
          )}
        </div>

        <p className="muted" style={{ marginBottom: 16 }}>
          Provider: <b>{provider}</b> {apiKey ? '(your key)' : '(server key from .env)'}. You can change this in Settings.
        </p>

        {error && <p className="banner" role="alert">{error}</p>}
        <button className="btn primary" disabled={!ready || busy}>{busy ? 'Starting...' : 'Start run'}</button>
      </div>
    </form>
  )
}
