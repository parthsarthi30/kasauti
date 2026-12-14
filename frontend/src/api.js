// Calls to the FastAPI backend. In development, Vite forwards /api to port 8000.
export const ACCEPT_THRESHOLD = 0.7 // plan section 2.4

async function call(path, body) {
  const options = body && {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
  const res = await fetch(`/api${path}`, options)
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error(
      typeof data?.detail === 'string' ? data.detail : `Request failed (${res.status}). Is the backend running?`,
    )
  }
  return data
}

export const listRuns = () => call('/runs')
export const getRun = (runId) => call(`/runs/${encodeURIComponent(runId)}`)

// payload: { mode, spec, filename, code, provider, apiKey }
export async function startRun(payload) {
  return (await call('/runs', { ...payload, apiKey: payload.apiKey || null })).run_id
}

// payload: { code, provider, apiKey }
export async function draftSpec(payload) {
  return (await call('/draft-spec', { ...payload, apiKey: payload.apiKey || null })).spec
}
