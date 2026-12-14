// Shows what each library did in this run. Everything is read from the run's state.

function findingsText(state, tool, clean) {
  const count = state.findings.filter((f) => f.tool === tool).length
  return count ? `${count} finding${count > 1 ? 's' : ''}, listed below` : clean
}

function toolRows(state) {
  const result = state.test_result
  // The judge and the report come after static analysis, so either one means it has run.
  const analysed = state.judgements.length > 0 || Boolean(state.report_md)
  const pending = state.status === 'running' ? 'Waiting' : 'Did not run'
  const testCount = (state.tests.match(/^\s*(async\s+)?def test_/gm) ?? []).length
  const properties = (state.tests.match(/^\s*@given\b/gm) ?? []).length
  const met = state.judgements.filter((j) => j.score >= 0.7).length
  const rounds = `${state.iteration} repair round${state.iteration === 1 ? '' : 's'}`

  return [
    ['LangGraph', 'Connects every step and runs the repair loop', rounds],
    [
      'LLM (Groq, Gemini or Ollama)',
      state.mode === 'generate'
        ? 'Reads the specification, writes the tests and the code'
        : 'Reads the specification, writes the tests and the documentation',
      state.requirements.length ? `${state.requirements.length} requirements found` : pending,
    ],
    ['Docker', 'Runs the code in an isolated sandbox with no network', result ? 'Sandbox used' : pending],
    [
      'pytest',
      'Runs the tests',
      result ? `${result.passed} passed, ${result.failed} failed${result.timed_out ? ', timed out' : ''}` : pending,
    ],
    [
      'Hypothesis',
      'Tries many generated inputs to find edge cases',
      !testCount ? pending
        : properties ? `${properties} property test${properties > 1 ? 's' : ''} out of ${testCount} test functions`
          : 'No property tests were written for this run',
    ],
    [
      'coverage.py (pytest-cov)',
      'Measures how much of the code the tests ran',
      result ? `${result.line_coverage}% lines, ${result.branch_coverage}% branches` : pending,
    ],
    ['Ruff', 'Looks for likely bugs and style problems', analysed ? findingsText(state, 'ruff', 'No issues') : pending],
    ['mypy', 'Checks types', analysed ? findingsText(state, 'mypy', 'No type errors') : pending],
    ['Bandit', 'Looks for security issues', analysed ? findingsText(state, 'bandit', 'No security issues') : pending],
    [
      'Radon',
      'Measures how complex each function is',
      analysed ? findingsText(state, 'radon', 'No function is above the limit of 10') : pending,
    ],
    [
      'DeepEval (G-Eval)',
      'An LLM judge that scores each requirement',
      state.judgements.length ? `${met} of ${state.requirements.length} requirements met` : pending,
    ],
  ]
}

export default function ToolsUsed({ state }) {
  return (
    <div className="card">
      <h3>Tools used in this run</h3>
      <div className="table-wrap">
        <table className="findings">
          <thead><tr><th>Tool</th><th>What it does</th><th>Result in this run</th></tr></thead>
          <tbody>
            {toolRows(state).map(([tool, job, outcome]) => (
              <tr key={tool}>
                <td><b>{tool}</b></td>
                <td>{job}</td>
                <td>{outcome}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted" style={{ marginTop: 12, fontSize: 13 }}>
        The app itself is built with FastAPI, Uvicorn, SQLite, React and Vite.
      </p>
    </div>
  )
}
