import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ACCEPT_THRESHOLD, getRun } from '../api'
import { ModeChip, Ring, StatusChip } from '../components'
import ToolsUsed from '../ToolsUsed'

// Display only. The router (C10) makes the real accept or reject decision, plan section 2.4.
function acceptChecks(s) {
  const waiting = !s.test_result
  const t = s.test_result
  return [
    {
      label: 'All tests pass',
      state: waiting || !t ? 'wait' : t.failed === 0 && !t.timed_out && t.passed > 0 ? 'ok' : 'bad',
    },
    {
      label: 'No high severity security findings',
      state: waiting ? 'wait' : s.findings.some((f) => f.tool === 'bandit' && f.severity === 'high') ? 'bad' : 'ok',
    },
    {
      label: `Every requirement scores ${ACCEPT_THRESHOLD} or higher`,
      state: !s.judgements.length ? 'wait' : s.judgements.every((j) => j.score >= ACCEPT_THRESHOLD) ? 'ok' : 'bad',
    },
  ]
}

const TICK = { ok: '✓', bad: '✕', wait: '…' }

function Checks({ state }) {
  return (
    <div className="card">
      <h3>Accept checks</h3>
      {acceptChecks(state).map((c) => (
        <div className="check" key={c.label}>
          <span className={`tick ${c.state}`} aria-hidden="true">{TICK[c.state]}</span>
          <span>{c.label}</span>
          <span className="muted" style={{ marginLeft: 'auto' }}>
            {c.state === 'ok' ? 'pass' : c.state === 'bad' ? 'fail' : 'pending'}
          </span>
        </div>
      ))}
    </div>
  )
}

function Tests({ result }) {
  return (
    <div className="card">
      <h3>Tests and coverage</h3>
      {!result ? (
        <p className="muted">Tests have not run yet.</p>
      ) : (
        <>
          <div className="rings">
            <Ring value={result.line_coverage} label="Line coverage" color="#5a6cf0" />
            <Ring value={result.branch_coverage} label="Branch coverage" color="#2f9e75" />
            <div className="ring" style={{ alignSelf: 'center', textAlign: 'left' }}>
              <div style={{ fontSize: 15, color: 'var(--ink)' }}>
                <b>{result.passed}</b> passed · <b>{result.failed}</b> failed
              </div>
              {result.timed_out && <span className="chip bad" style={{ marginTop: 8 }}>Timed out</span>}
            </div>
          </div>
          {result.errors.length > 0 && (
            <pre className="code mono" style={{ marginTop: 16 }}>{result.errors.join('\n\n')}</pre>
          )}
        </>
      )}
    </div>
  )
}

function Requirements({ reqs, judgements }) {
  const byId = Object.fromEntries(judgements.map((j) => [j.requirement_id, j]))
  return (
    <div className="card">
      <h3>Requirements and judge scores</h3>
      {reqs.map((r) => {
        const j = byId[r.id]
        const ok = j && j.score >= ACCEPT_THRESHOLD
        return (
          <div className="req" key={r.id}>
            <div className="req-top">
              <span><b>{r.id}</b>{r.text}</span>
              <span className="muted">{j ? j.score.toFixed(2) : '–'}</span>
            </div>
            <div className="bar" role="img" aria-label={j ? `Score ${j.score}` : 'Not judged yet'}>
              {j && <i className={ok ? 'ok' : 'bad'} style={{ width: `${j.score * 100}%` }} />}
              <span className="mark" style={{ left: `${ACCEPT_THRESHOLD * 100}%` }} title={`Threshold ${ACCEPT_THRESHOLD}`} />
            </div>
            <div className="reason">{j ? j.reason : 'Not judged yet.'}</div>
          </div>
        )
      })}
    </div>
  )
}

function Findings({ findings }) {
  return (
    <div className="card">
      <h3>Static and security findings</h3>
      {findings.length === 0 ? (
        <p className="muted">No findings.</p>
      ) : (
        <div className="table-wrap">
          <table className="findings">
            <thead><tr><th>Tool</th><th>Severity</th><th>Line</th><th>Code</th><th>Message</th></tr></thead>
            <tbody>
              {findings.map((f, i) => (
                <tr key={i}>
                  <td>{f.tool}</td>
                  <td><span className={`chip ${f.severity}`}>{f.severity}</span></td>
                  <td>{f.line}</td>
                  <td className="mono">{f.code}</td>
                  <td>{f.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function Sources({ state }) {
  const [tab, setTab] = useState('code')
  const tabs = [['code', 'Code', state.code], ['tests', 'Tests', state.tests], ['report', 'Report', state.report_md]]
  const body = tabs.find((t) => t[0] === tab)[2]
  return (
    <div className="card">
      <div className="segment tabs" role="group" aria-label="Source">
        {tabs.map(([id, label]) => (
          <button key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>{label}</button>
        ))}
      </div>
      <pre className="code mono">{body || 'Nothing here yet.'}</pre>
    </div>
  )
}

export default function RunPage() {
  const { id } = useParams()
  const [state, setState] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    setState(null); setError('')
    let stopped = false
    let timer
    async function poll() {
      try {
        const run = await getRun(id)
        if (stopped) return
        setState(run)
        if (run.status === 'running') timer = setTimeout(poll, 2000)
      } catch (e) {
        if (!stopped) setError(e.message)
      }
    }
    poll()
    return () => { stopped = true; clearTimeout(timer) }
  }, [id])

  if (error) return <p className="banner" role="alert">{error}</p>
  if (!state) return <p className="empty">Loading...</p>

  return (
    <>
      <div className="greeting">
        <Link to="/" className="back">← All runs</Link>
        <div className="detail-head">
          <h2 className="mono" style={{ fontSize: 20 }}>{state.run_id}</h2>
          <div className="chips">
            <ModeChip mode={state.mode} />
            <StatusChip status={state.status} />
            <span className="chip plain">Round {state.iteration}</span>
          </div>
        </div>
        <p>{state.spec}</p>
      </div>

      {state.status === 'running' && (
        <p className="banner" role="status">Working... {state.step ? `last finished step: ${state.step}` : 'starting'}</p>
      )}
      {state.error && <p className="banner" role="alert">The run stopped. {state.error}</p>}

      {state.questions.length > 0 && (
        <div className="card">
          <h3>Questions from Kasauti</h3>
          <ol className="q-list">{state.questions.map((q) => <li key={q}>{q}</li>)}</ol>
        </div>
      )}

      <div className="grid two">
        <Checks state={state} />
        <Tests result={state.test_result} />
      </div>

      <ToolsUsed state={state} />

      <Requirements reqs={state.requirements} judgements={state.judgements} />

      {state.feedback && (
        <div className="card">
          <h3>Last feedback to code writer</h3>
          <p style={{ fontSize: 14, lineHeight: 1.55 }}>{state.feedback}</p>
        </div>
      )}

      <Findings findings={state.findings} />
      <Sources state={state} />
    </>
  )
}
