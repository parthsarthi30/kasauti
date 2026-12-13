import { NavLink } from 'react-router-dom'

const ICONS = {
  runs: 'M4 6h16M4 12h16M4 18h10',
  plus: 'M12 5v14M5 12h14',
  gear: 'M4 7h10M18 7h2M4 17h2M10 17h10M14 4v6M6 14v6',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zm9 16-4-4',
  filter: 'M4 5h16l-6 8v6l-4-2v-4z',
}

export function Icon({ name }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  )
}

export function Rail() {
  const link = ({ isActive }) => 'rail-link' + (isActive ? ' active' : '')
  return (
    <nav className="rail" aria-label="Main">
      <div className="logo" aria-hidden="true">K</div>
      <NavLink to="/" end className={link} title="Runs" aria-label="Runs"><Icon name="runs" /></NavLink>
      <NavLink to="/new" className={link} title="New run" aria-label="New run"><Icon name="plus" /></NavLink>
      <NavLink to="/settings" className={link} title="Settings" aria-label="Settings"><Icon name="gear" /></NavLink>
    </nav>
  )
}

export function Header({ title, theme, setTheme }) {
  return (
    <header className="header">
      <h1>{title}</h1>
      <div className="header-tools">
        <div className="segment" role="group" aria-label="Theme">
          <button aria-pressed={theme === 'light'} onClick={() => setTheme('light')}>Light</button>
          <button aria-pressed={theme === 'dark'} onClick={() => setTheme('dark')}>Dark</button>
        </div>
        <div className="avatar-pill">
          <span className="dot">EN</span>
          <span>Engineer<small>Kasauti</small></span>
        </div>
      </div>
    </header>
  )
}

const STATUS_LABEL = { accepted: 'Accepted', unresolved: 'Unresolved', running: 'Running' }

export function StatusChip({ status }) {
  return <span className={`chip ${status}`}>{STATUS_LABEL[status] ?? status}</span>
}

export function ModeChip({ mode }) {
  return <span className="chip mode plain">{mode === 'generate' ? 'Generate' : 'Evaluate'}</span>
}

export function StatCard({ value, label, sub, ring, tint }) {
  return (
    <div className="stat" style={{ '--ring': ring, '--tint': tint }}>
      <div className="num">{value}</div>
      <div><b>{label}</b><span>{sub}</span></div>
    </div>
  )
}

// Percent ring (coverage). value is from 0 to 100.
export function Ring({ value, label, color = 'var(--accent)' }) {
  const r = 30
  const c = 2 * Math.PI * r
  const pct = Math.max(0, Math.min(100, value))
  return (
    <div className="ring">
      <svg width="84" height="84" viewBox="0 0 84 84" role="img" aria-label={`${label} ${pct.toFixed(0)} percent`}>
        <circle cx="42" cy="42" r={r} fill="none" stroke="var(--line)" strokeWidth="8" />
        <circle cx="42" cy="42" r={r} fill="none" stroke={color} strokeWidth="8" strokeLinecap="round"
          strokeDasharray={`${(c * pct) / 100} ${c}`} transform="rotate(-90 42 42)" />
        <text x="42" y="47" textAnchor="middle" className="val">{pct.toFixed(0)}%</text>
      </svg>
      {label}
    </div>
  )
}

export function formatDate(iso) {
  return new Date(iso).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}
