import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from vriddhi_jarvis_engine import DB_PATH, REPORTS_DIR, init_db, jarvis_plan_dag, run_full_client_automation

HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Vriddhi OS — Multi-Client Jarvis & SEO/AEO/GEO Engine</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0b1020; color: #e8eefc; margin: 0; padding: 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  h1 { margin: 0 0 6px; font-size: 22px; }
  .sub { color: #9fb0d6; margin-bottom: 18px; font-size: 13px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-bottom: 18px; }
  .card { background: #131b33; border: 1px solid #24325c; border-radius: 10px; padding: 16px; }
  label { display: block; font-size: 12px; color: #a7b8de; margin-bottom: 4px; }
  input, select { width: 100%; box-sizing: border-box; padding: 9px 10px; border-radius: 7px; border: 1px solid #2c3e70; background: #0c1326; color: #fff; margin-bottom: 10px; }
  button { background: #2563eb; color: #fff; border: 0; border-radius: 7px; padding: 10px 14px; font-weight: 600; cursor: pointer; margin-right: 8px; }
  button.sec { background: #0f766e; }
  pre { background: #080d1a; border: 1px solid #1e2b50; border-radius: 8px; padding: 12px; overflow: auto; font-size: 12px; max-height: 360px; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { border-bottom: 1px solid #223059; padding: 8px; text-align: left; }
  .pill { display: inline-block; padding: 2px 8px; border-radius: 999px; background: #1d3566; color: #93c5fd; font-size: 11px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Vriddhi Multi-Client Automation &amp; SEO / AEO / GEO Console</h1>
  <div class="sub">Jarvis DAG Orchestrator + Real SEO / AEO / GEO Website Auditor + Multi-Client Pain Points, Delivery, Reporting &amp; Invoicing</div>

  <div class="card" style="margin-bottom:18px;">
    <div class="grid">
      <div>
        <label>Client / Business Name</label>
        <input id="client_name" value="Yuva Educational Institutions">
      </div>
      <div>
        <label>Website URL (SEO + AEO + GEO Audit)</label>
        <input id="website" value="https://yuvaedu.org">
      </div>
      <div>
        <label>Industry / Vertical</label>
        <select id="vertical">
          <option value="Education & Admissions">Education &amp; Admissions</option>
          <option value="Healthcare & Dental/Aesthetics">Healthcare &amp; Dental/Aesthetics</option>
          <option value="Real Estate & RERA">Real Estate &amp; RERA</option>
          <option value="B2B & Agency Services">B2B &amp; Agency Services</option>
        </select>
      </div>
      <div>
        <label>Safe-Mode / Recipient Phone</label>
        <input id="phone" value="918121921246">
      </div>
    </div>
    <label>Jarvis Objective / Campaign Goal</label>
    <input id="goal" value="Audit SEO + AEO + GEO, map client pain points, generate project delivery plan, monthly KPI report &amp; invoice">
    <button onclick="runPlan()">1. Jarvis Plan DAG &amp; Pain Points</button>
    <button class="sec" onclick="runFull()">2. Run Full Audit + Report + Invoice + Webhook</button>
  </div>

  <div class="grid">
    <div class="card">
      <div class="pill">SEO / AEO / GEO &amp; JARVIS OUTPUT</div>
      <pre id="output">Ready. Click "1. Jarvis Plan DAG & Pain Points" or "2. Run Full Audit + Report + Invoice + Webhook".</pre>
    </div>
    <div class="card">
      <div class="pill">RECENT CLIENT RUNS (SQLITE + REPORTS)</div>
      <div id="runs_table" style="margin-top:10px;">Loading...</div>
    </div>
  </div>
</div>
<script>
async function runPlan() {
  const res = await fetch('/api/jarvis-plan', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      client_name: document.getElementById('client_name').value,
      website: document.getElementById('website').value,
      vertical: document.getElementById('vertical').value,
      goal: document.getElementById('goal').value
    })
  });
  const data = await res.json();
  document.getElementById('output').textContent = JSON.stringify(data, null, 2);
}

async function runFull() {
  document.getElementById('output').textContent = 'Running SEO + AEO + GEO audit and generating report/invoice...';
  const res = await fetch('/api/run-client', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      client_name: document.getElementById('client_name').value,
      website: document.getElementById('website').value,
      vertical: document.getElementById('vertical').value,
      phone: document.getElementById('phone').value,
      goal: document.getElementById('goal').value,
      send_webhook: true
    })
  });
  const data = await res.json();
  document.getElementById('output').textContent = JSON.stringify(data, null, 2);
  loadRuns();
}

async function loadRuns() {
  const res = await fetch('/api/runs');
  const rows = await res.json();
  if (!rows.length) {
    document.getElementById('runs_table').innerHTML = '<div style="color:#9fb0d6">No runs recorded yet.</div>';
    return;
  }
  let html = '<table><tr><th>Client</th><th>SEO/AEO/GEO</th><th>Invoice / Webhook</th></tr>';
  for (const r of rows) {
    html += `<tr><td><strong>${r.client_name}</strong><br><span style="color:#9fb0d6">${r.website}</span></td><td>SEO ${r.seo_score} | AEO ${r.aeo_score} | GEO ${r.geo_score}<br><strong>Overall ${r.overall_score}/100</strong></td><td>${r.webhook_status}<br><span style="color:#9fb0d6">${r.report_path.split('/').pop()}</span></td></tr>`;
  }
  html += '</table>';
  document.getElementById('runs_table').innerHTML = html;
}
loadRuns();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, obj):
        body = json.dumps(obj, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/runs":
            init_db()
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute("SELECT id, created_at, client_name, website, vertical, seo_score, aeo_score, geo_score, overall_score, webhook_status, report_path FROM client_runs ORDER BY id DESC LIMIT 15")]
            conn.close()
            self._send_json(200, rows)
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        data = json.loads(raw or "{}")
        if self.path == "/api/jarvis-plan":
            plan = jarvis_plan_dag(data.get("goal", ""), data.get("client_name", "Client"), data.get("vertical", ""))
            self._send_json(200, plan)
        elif self.path == "/api/run-client":
            result = run_full_client_automation(
                client_name=data.get("client_name", "Vriddhi Client"),
                website=data.get("website", "https://yuvaedu.org"),
                vertical=data.get("vertical", "Education & Admissions"),
                phone=data.get("phone", "918121921246"),
                goal=data.get("goal", ""),
                send_webhook=bool(data.get("send_webhook", True)),
            )
            self._send_json(200, result)
        else:
            self._send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    init_db()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8099), Handler)
    print("Vriddhi Unified Console listening on http://127.0.0.1:8099")
    server.serve_forever()
