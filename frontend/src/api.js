// Mock data for now. In C12, replace these three functions with fetch() calls:
//   listRuns  -> GET  /runs
//   getRun    -> GET  /runs/{id}
//   startRun  -> POST /runs
import mock from './mock.json'

const delay = (v) => new Promise((r) => setTimeout(() => r(v), 120))

export const ACCEPT_THRESHOLD = 0.7 // plan section 2.4

export function listRuns() {
  return delay(
    mock.runs.map(({ created_at, state }) => ({
      run_id: state.run_id,
      created_at,
      mode: state.mode,
      status: state.status,
      spec_preview: state.spec.slice(0, 80),
    })),
  )
}

export async function getRun(runId) {
  const hit = mock.runs.find((r) => r.state.run_id === runId)
  if (!hit) throw new Error(`Run ${runId} not found`)
  return delay(hit.state)
}

// payload: { mode, spec, filename, code, provider, apiKey }
// The mock only returns the id of one run. apiKey is never stored.
export async function startRun() {
  return delay(mock.runs[0].state.run_id)
}
