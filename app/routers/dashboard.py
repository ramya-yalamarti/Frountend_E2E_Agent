"""
Dashboard - Simple HTML dashboard served by FastAPI.
No React needed. Polls execution status and shows live progress.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["dashboard"])


@router.get("/", response_class=HTMLResponse)
async def dashboard():
    return DASHBOARD_HTML


DASHBOARD_HTML = """<!DOCTYPE html>
<html><head>
<meta charset="UTF-8">
<title>INT-AUTO Dashboard</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background:#0f0f1a; color:#e0e0e0; min-height:100vh; }

  .container { max-width:900px; margin:0 auto; padding:2rem 1.5rem; }

  h1 { font-size:1.5rem; font-weight:600; margin-bottom:0.5rem; }
  .subtitle { color:#888; font-size:0.9rem; margin-bottom:2rem; }

  /* Start form */
  .start-section { text-align:center; padding:3rem 0; }
  .start-form { display:flex; gap:0.75rem; justify-content:center; align-items:center; flex-wrap:wrap; margin-top:1rem; }
  select, button { font-family:inherit; font-size:0.9rem; padding:0.6rem 1.2rem; border-radius:8px; border:1px solid #333; background:#1a1a2e; color:#e0e0e0; cursor:pointer; }
  select { min-width:300px; }
  .btn-primary { background:#00c853; color:#000; border:none; font-weight:600; }
  .btn-primary:hover { background:#00e676; }
  .btn-primary:disabled { opacity:0.5; cursor:not-allowed; }
  .btn-warning { background:#f9ab00; color:#000; border:none; font-weight:600; }
  .btn-outline { background:transparent; border:1px solid #555; color:#e0e0e0; }
  .btn-outline:hover { border-color:#00c853; color:#00c853; }
  .btn-sm { padding:0.35rem 0.7rem; font-size:0.8rem; border-radius:6px; }
  .btn-pass { background:rgba(52,168,83,0.15); color:#34a853; border:1px solid #34a853; }
  .btn-fail { background:rgba(234,67,53,0.15); color:#ea4335; border:1px solid #ea4335; }
  .btn-skip { background:rgba(154,160,166,0.15); color:#9aa0a6; border:1px solid #9aa0a6; }

  /* Execution view */
  .exec-view { display:none; }
  .exec-view.active { display:block; }

  .exec-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:1.5rem; }
  .target-name { font-size:1.25rem; font-weight:600; }
  .target-url { font-family:'JetBrains Mono', monospace; font-size:0.85rem; color:#00c853; }

  .status-badge { padding:0.3rem 0.8rem; border-radius:6px; font-size:0.8rem; font-weight:700; letter-spacing:0.5px; }
  .status-running { background:rgba(0,200,83,0.15); color:#00c853; animation:pulse 2s infinite; }
  .status-paused { background:rgba(249,171,0,0.15); color:#f9ab00; }
  .status-completed { background:rgba(52,168,83,0.15); color:#34a853; }
  .status-error { background:rgba(234,67,53,0.15); color:#ea4335; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.6} }

  /* Progress */
  .progress-card { background:#1a1a2e; border:1px solid #2a2a3e; border-radius:10px; padding:1.25rem; margin-bottom:1.25rem; }
  .stats { display:flex; gap:1.5rem; align-items:baseline; margin-bottom:0.75rem; }
  .stat-big { font-size:2rem; font-weight:700; }
  .stat-dim { font-size:1.2rem; color:#888; font-weight:400; }
  .stat-pass { color:#34a853; font-weight:600; }
  .stat-fail { color:#ea4335; font-weight:600; }
  .progress-track { width:100%; height:10px; background:#0f0f1a; border-radius:5px; overflow:hidden; }
  .progress-fill { height:100%; background:#00c853; border-radius:5px; transition:width 0.5s ease; }
  .running-label { margin-top:0.75rem; font-size:0.9rem; color:#888; }
  .running-label strong { color:#e0e0e0; }

  /* Controls */
  .controls { display:flex; gap:0.75rem; margin-bottom:1.25rem; }

  /* Test case list */
  .tc-list { margin-bottom:1.25rem; }
  .tc-item { display:flex; align-items:center; gap:0.75rem; padding:0.6rem 0; border-bottom:1px solid #1a1a2e; }
  .tc-num { font-size:0.8rem; color:#666; min-width:2rem; }
  .tc-title { flex:1; font-size:0.9rem; }
  .tc-status { font-size:0.75rem; font-weight:600; padding:0.2rem 0.5rem; border-radius:4px; }
  .tc-pending { color:#666; }
  .tc-running { color:#00c853; animation:pulse 1.5s infinite; }
  .tc-passed { color:#34a853; }
  .tc-failed { color:#ea4335; }
  .tc-skipped { color:#9aa0a6; }

  /* Failed queue */
  .failed-queue { background:#1a1a2e; border:1px solid #ea4335; border-left:4px solid #ea4335; border-radius:10px; padding:1.25rem; margin-bottom:1.25rem; }
  .fq-title { color:#ea4335; font-size:1rem; margin-bottom:0.75rem; }
  .fq-item { display:flex; justify-content:space-between; align-items:center; padding:0.6rem 0; border-bottom:1px solid #2a2a3e; gap:1rem; }
  .fq-item:last-child { border-bottom:none; }
  .fq-name { font-size:0.9rem; }
  .fq-error { font-size:0.78rem; color:#ea4335; opacity:0.8; }
  .fq-actions { display:flex; gap:0.4rem; }

  /* Results summary */
  .results-card { background:#1a1a2e; border:1px solid #2a2a3e; border-radius:10px; padding:2rem; text-align:center; margin-bottom:1.25rem; }
  .result-pass { font-size:1.2rem; color:#34a853; font-weight:600; }
  .result-mixed { font-size:1.2rem; color:#f9ab00; font-weight:600; }

  .error-msg { color:#ea4335; padding:0.5rem; font-size:0.9rem; }
  .hidden { display:none; }
</style>
</head><body>
<div class="container">
  <h1>INT-AUTO</h1>
  <p class="subtitle">Automated E2E Testing — Watch tests run in the Chromium window</p>

  <!-- Start Section -->
  <div id="start-section" class="start-section">
    <p style="color:#888; margin-bottom:1rem;">Select a target and run all test cases.</p>
    <div class="start-form">
      <select id="target-select"></select>
      <button class="btn-primary" id="start-btn" onclick="startExecution()">Run All Tests</button>
    </div>
    <p id="start-error" class="error-msg hidden"></p>
  </div>

  <!-- Execution View -->
  <div id="exec-view" class="exec-view">
    <div class="exec-header">
      <div>
        <div class="target-name" id="exec-target"></div>
        <div class="target-url" id="exec-url"></div>
      </div>
      <span class="status-badge" id="exec-status-badge"></span>
    </div>

    <!-- Progress -->
    <div class="progress-card">
      <div class="stats">
        <span class="stat-big"><span id="completed">0</span><span class="stat-dim">/<span id="total">0</span></span></span>
        <span class="stat-pass"><span id="passed">0</span> passed</span>
        <span class="stat-fail"><span id="failed">0</span> failed</span>
      </div>
      <div class="progress-track">
        <div class="progress-fill" id="progress-bar" style="width:0%"></div>
      </div>
      <p class="running-label" id="running-label"></p>
    </div>

    <!-- Controls -->
    <div class="controls">
      <button class="btn-warning hidden" id="take-control-btn" onclick="takeControl()">Take Control</button>
      <button class="btn-primary hidden" id="release-btn" onclick="releaseControl()">Release Control</button>
      <button class="btn-primary hidden" id="new-run-btn" onclick="newRun()">New Run</button>
    </div>

    <!-- Test Cases -->
    <div class="progress-card">
      <div id="tc-list" class="tc-list"></div>
    </div>

    <!-- Failed Queue -->
    <div id="failed-queue" class="failed-queue hidden">
      <h3 class="fq-title">Failed (<span id="fq-count">0</span>)</h3>
      <div id="fq-items"></div>
    </div>

    <!-- Results -->
    <div id="results-card" class="results-card hidden">
      <p id="results-text"></p>
    </div>
  </div>
</div>

<script>
let executionId = null;
let pollInterval = null;

// Load targets on page load
async function loadTargets() {
  try {
    const resp = await fetch('/api/targets');
    const targets = await resp.json();
    const sel = document.getElementById('target-select');
    if (targets.length === 0) {
      const opt = document.createElement('option');
      opt.textContent = 'No targets found — run: curl -X POST http://localhost:8002/api/seed/krema';
      sel.appendChild(opt);
      return;
    }
    targets.forEach(t => {
      const opt = document.createElement('option');
      opt.value = t.id;
      opt.textContent = t.name + ' — ' + t.base_url;
      sel.appendChild(opt);
    });
  } catch (e) {
    console.error('Failed to load targets:', e);
    document.getElementById('start-error').textContent = 'Failed to load targets: ' + e.message;
    document.getElementById('start-error').classList.remove('hidden');
  }
}

async function startExecution() {
  const targetId = document.getElementById('target-select').value;
  if (!targetId) return;

  const btn = document.getElementById('start-btn');
  btn.disabled = true;
  btn.textContent = 'Starting...';
  document.getElementById('start-error').classList.add('hidden');

  try {
    const resp = await fetch('/api/execution/start', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({target_id: targetId}),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || 'Failed to start');

    executionId = data.execution_id;
    document.getElementById('start-section').classList.add('hidden');
    document.getElementById('exec-view').classList.add('active');
    startPolling();
  } catch (e) {
    document.getElementById('start-error').textContent = e.message;
    document.getElementById('start-error').classList.remove('hidden');
    btn.disabled = false;
    btn.textContent = 'Run All Tests';
  }
}

function startPolling() {
  if (pollInterval) clearInterval(pollInterval);
  pollInterval = setInterval(pollStatus, 1500);
  pollStatus();
}

async function pollStatus() {
  if (!executionId) return;
  try {
    const resp = await fetch('/api/execution/' + executionId + '/status');
    const s = await resp.json();
    updateUI(s);
    if (s.status === 'completed' || s.status === 'error') {
      clearInterval(pollInterval);
      pollInterval = null;
    }
  } catch (e) {}
}

function updateUI(s) {
  document.getElementById('exec-target').textContent = s.target_name;
  document.getElementById('exec-url').textContent = s.base_url;

  const badge = document.getElementById('exec-status-badge');
  badge.textContent = s.status.toUpperCase();
  badge.className = 'status-badge status-' + s.status;

  document.getElementById('completed').textContent = s.completed;
  document.getElementById('total').textContent = s.total;
  document.getElementById('passed').textContent = s.passed;
  document.getElementById('failed').textContent = s.failed;
  document.getElementById('progress-bar').style.width = s.progress_pct + '%';

  const label = document.getElementById('running-label');
  if (s.current_test_name) {
    label.innerHTML = 'Running: <strong>' + s.current_test_name + '</strong>';
  } else {
    label.innerHTML = '';
  }

  // Controls
  const takeBtn = document.getElementById('take-control-btn');
  const releaseBtn = document.getElementById('release-btn');
  const newRunBtn = document.getElementById('new-run-btn');

  takeBtn.classList.toggle('hidden', s.status !== 'running');
  releaseBtn.classList.toggle('hidden', s.status !== 'paused');
  newRunBtn.classList.toggle('hidden', s.status !== 'completed' && s.status !== 'error');

  // Test case list
  const tcList = document.getElementById('tc-list');
  tcList.innerHTML = s.test_cases.map((tc, i) => {
    const statusClass = 'tc-' + tc.status;
    const statusText = tc.status === 'running' ? '● RUNNING' :
                       tc.status === 'passed' ? '✓ PASS' :
                       tc.status === 'failed' ? '✗ FAIL' :
                       tc.status === 'skipped' ? '— SKIP' : '○ PENDING';
    const error = tc.error_message ? '<div style="font-size:0.75rem;color:#ea4335;margin-left:2.75rem;">' + tc.error_message + '</div>' : '';
    return '<div class="tc-item"><span class="tc-num">#' + (i+1) + '</span><span class="tc-title">' + tc.title + '</span><span class="tc-status ' + statusClass + '">' + statusText + '</span></div>' + error;
  }).join('');

  // Failed queue
  const fq = document.getElementById('failed-queue');
  const fqItems = document.getElementById('fq-items');
  if (s.failed_queue.length > 0) {
    fq.classList.remove('hidden');
    document.getElementById('fq-count').textContent = s.failed_queue.length;
    fqItems.innerHTML = s.failed_queue.map(tc =>
      '<div class="fq-item">' +
        '<div><div class="fq-name">' + tc.title + '</div>' +
          (tc.error_message ? '<div class="fq-error">' + tc.error_message + '</div>' : '') +
        '</div>' +
        '<div class="fq-actions">' +
          '<button class="btn-sm btn-outline" onclick="rerunTC(&quot;' + tc.tc_id + '&quot;)">Re-run</button>' +
          '<button class="btn-sm btn-skip" onclick="verdictTC(&quot;' + tc.tc_id + '&quot;,&quot;skip&quot;)">Skip</button>' +
          '<button class="btn-sm btn-pass" onclick="verdictTC(&quot;' + tc.tc_id + '&quot;,&quot;pass&quot;)">Pass</button>' +
          '<button class="btn-sm btn-fail" onclick="verdictTC(&quot;' + tc.tc_id + '&quot;,&quot;fail&quot;)">Fail</button>' +
        '</div>' +
      '</div>'
    ).join('');
  } else {
    fq.classList.add('hidden');
  }

  // Results
  const results = document.getElementById('results-card');
  const resultsText = document.getElementById('results-text');
  if (s.status === 'completed' || s.status === 'error') {
    results.classList.remove('hidden');
    if (s.failed === 0) {
      resultsText.className = 'result-pass';
      resultsText.textContent = 'All ' + s.total + ' tests passed!';
    } else {
      resultsText.className = 'result-mixed';
      resultsText.textContent = s.passed + '/' + s.total + ' passed, ' + s.failed + ' failed.';
    }
  } else {
    results.classList.add('hidden');
  }
}

async function takeControl() {
  if (!executionId) return;
  await fetch('/api/execution/' + executionId + '/take-control', {method:'POST'});
}

async function releaseControl() {
  if (!executionId) return;
  await fetch('/api/execution/' + executionId + '/release-control', {method:'POST'});
}

async function rerunTC(tcId) {
  if (!executionId) return;
  await fetch('/api/execution/' + executionId + '/tc/' + tcId + '/rerun', {method:'POST'});
  if (!pollInterval) startPolling();
}

async function verdictTC(tcId, verdict) {
  if (!executionId) return;
  await fetch('/api/execution/' + executionId + '/tc/' + tcId + '/verdict', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({verdict: verdict}),
  });
  pollStatus();
}

function newRun() {
  executionId = null;
  document.getElementById('exec-view').classList.remove('active');
  document.getElementById('start-section').classList.remove('hidden');
  document.getElementById('start-btn').disabled = false;
  document.getElementById('start-btn').textContent = 'Run All Tests';
}

loadTargets();
</script>
</body></html>
"""
