import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { listRuns } from '../api'
import { Icon, ModeChip, StatCard, StatusChip, formatDate } from '../components'

export default function RunsPage() {
  const [runs, setRuns] = useState(null)
  const [error, setError] = useState('')
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('all')

  useEffect(() => {
    listRuns().then(setRuns).catch((e) => setError(e.message))
  }, [])

  const counts = useMemo(() => {
    const c = { all: 0, accepted: 0, unresolved: 0, running: 0 }
    ;(runs ?? []).forEach((r) => { c.all++; c[r.status]++ })
    return c
  }, [runs])

  const shown = (runs ?? []).filter(
    (r) =>
      (status === 'all' || r.status === status) &&
      (r.spec_preview + r.run_id).toLowerCase().includes(q.toLowerCase()),
  )

  return (
    <>
      <div className="greeting">
        <h2>Welcome back</h2>
        <p>Write a specification or upload code, and Kasauti will verify it.</p>
      </div>

      <div className="toolbar">
        <label className="field grow">
          <Icon name="search" />
          <input placeholder="Search runs..." value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search runs" />
        </label>
        <label className="field">
          <Icon name="filter" />
          <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status">
            <option value="all">All runs</option>
            <option value="accepted">Accepted</option>
            <option value="unresolved">Unresolved</option>
            <option value="running">Running</option>
          </select>
        </label>
        <Link to="/new" className="btn primary" style={{ display: 'inline-flex', alignItems: 'center' }}>+ New run</Link>
      </div>

      <section className="stats" aria-label="Summary">
        <StatCard value={counts.all} label="Runs" sub="in history" ring="#5a6cf0" tint="linear-gradient(135deg, rgba(168,156,255,.35), transparent 70%)" />
        <StatCard value={counts.accepted} label="Accepted" sub="all checks passed" ring="#2f9e75" tint="linear-gradient(135deg, rgba(132,222,190,.4), transparent 70%)" />
        <StatCard value={counts.unresolved} label="Unresolved" sub="needs a look" ring="#d0586a" tint="linear-gradient(135deg, rgba(255,170,160,.38), transparent 70%)" />
        <StatCard value={counts.running} label="Running" sub="in progress" ring="#3d6fd8" tint="linear-gradient(135deg, rgba(140,185,255,.38), transparent 70%)" />
      </section>

      {error && <p className="banner">{error}</p>}
      {!runs && !error && <p className="empty">Loading...</p>}

      {runs && (
        <>
          <div className="list-head" aria-hidden="true">
            <span>Run</span><span>Mode</span><span>Created</span><span>Status</span>
          </div>
          {shown.map((r) => (
            <Link key={r.run_id} to={`/runs/${r.run_id}`} className="row">
              <div style={{ minWidth: 0 }}>
                <div className="title">{r.spec_preview}{r.spec_preview.length >= 80 ? '…' : ''}</div>
                <div className="meta mono">{r.run_id}</div>
              </div>
              <div className="col-mode"><ModeChip mode={r.mode} /></div>
              <div className="col-date muted">{formatDate(r.created_at)}</div>
              <div><StatusChip status={r.status} /></div>
            </Link>
          ))}
          {shown.length === 0 && <p className="empty">No runs found.</p>}
        </>
      )}
    </>
  )
}
