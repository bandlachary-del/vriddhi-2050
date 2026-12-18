DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>VRIDDHI — Single-Click Client Pain-Point, Segregated CRM &amp; Automation OS</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #090d16; color: #f8fafc; }
    .wrap { max-width: 1280px; margin: 0 auto; padding: 20px; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; border-bottom: 1px solid #1e293b; padding-bottom: 14px; margin-bottom: 16px; }
    .cards { display: flex; gap: 10px; }
    .stat { background: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 8px 14px; }
    .stat .lbl { font-size: 11px; color: #94a3b8; }
    .stat .val { font-size: 17px; font-weight: 700; }
    .panel { background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 16px; margin-bottom: 16px; }
    .panel.accent { border-color: #0f766e; }
    .grid-form { display: grid; grid-template-columns: 1.3fr 1.6fr 1.1fr 0.9fr 1.1fr 0.9fr auto; gap: 8px; }
    @media (max-width: 1000px) { .grid-form { grid-template-columns: 1fr; } }
    input, select { padding: 9px; border-radius: 6px; border: 1px solid #334155; background: #090d16; color: #fff; width: 100%; }
    button { padding: 9px 14px; border-radius: 6px; border: 0; font-weight: 700; cursor: pointer; }
    .btn-green { background: #10b981; color: #052e16; }
    .btn-blue { background: #2563eb; color: #fff; }
    .btn-sm { padding: 5px 9px; font-size: 11px; background: #1e293b; color: #fff; border: 1px solid #334155; }
    .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); gap: 16px; }
    .fix-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 10px; margin-top: 12px; }
    .fix-card { background: #090d16; border: 1px solid #1e293b; border-radius: 8px; padding: 12px; }
    .crm-item { background: #090d16; border: 1px solid #1e293b; border-radius: 8px; padding: 11px; margin-bottom: 10px; }
    .pill { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; margin-right: 6px; background: #1e293b; color: #38bdf8; }
    .pill.score { background: #064e3b; color: #34d399; }
    pre { background: #090d16; border: 1px solid #1e293b; padding: 10px; border-radius: 6px; overflow-x: auto; font-size: 12px; white-space: pre-wrap; }
    .job-row { border-bottom: 1px solid #1e293b; padding: 8px 0; font-size: 13px; }
    a { color: #38bdf8; text-decoration: none; font-size: 12px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <div style="font-size:22px;font-weight:800;">VRIDDHI — Single-Click Client Pain-Point, CRM &amp; Automation Hub</div>
        <div id="statusLine" style="font-size:13px;color:#94a3b8;margin-top:4px;">Loading live system state...</div>
        <div style="margin-top:6px;display:flex;gap:14px;flex-wrap:wrap;">
          <a href="/health" target="_blank">/health</a>
          <a href="/crm" target="_blank">/crm JSON</a>
          <a href="/jobs" target="_blank">/jobs JSON</a>
          <a href="/docs" target="_blank">/docs API</a>
          <a href="http://127.0.0.1:8098" target="_blank">Legacy :8098</a>
        </div>
      </div>
      <div class="cards">
        <div class="stat"><div class="lbl">CRM CLIENTS</div><div class="val" id="crmCount">0</div></div>
        <div class="stat"><div class="lbl">CREDITS</div><div class="val" id="creditCount" style="color:#34d399;">1000</div></div>
        <div class="stat"><div class="lbl">JOBS</div><div class="val" id="jobCount">0</div></div>
      </div>
    </div>

    <div class="panel accent">
      <h2 style="margin:0 0 10px 0;font-size:16px;color:#2dd4bf;">1. Single-Click Client Pain-Point Resolver, CRM Segregation, Report &amp; Omni-Route</h2>
      <form id="resolveForm" class="grid-form">
        <input id="clientName" value="Yuva Educational Institutions" placeholder="Client Name" />
        <input id="target" value="https://yuvaedu.org" placeholder="https://client-site.com" required />
        <input id="niche" value="Education & Admissions" placeholder="Niche" />
        <select id="region">
          <option value="India">India</option>
          <option value="UAE">UAE</option>
          <option value="UK">UK</option>
          <option value="USA">USA</option>
        </select>
        <input id="recipient" value="+918121921246" placeholder="+918121921246" />
        <select id="channel">
          <option value="whatsapp">WhatsApp</option>
          <option value="voice">AI Voice</option>
          <option value="email">Email</option>
          <option value="sms">SMS</option>
        </select>
        <button type="submit" id="resolveBtn" class="btn-green">Run 1-Click Automation</button>
      </form>
      <div id="auditSummary" style="margin-top:10px;font-size:13px;color:#93c5fd;"></div>
      <div id="fixesGrid" class="fix-grid"></div>
    </div>

    <div class="cols">
      <div class="panel">
        <h2 style="margin:0 0 10px 0;font-size:16px;">2. Segregated Client CRM (Score, Stage, Follow-Up, Nurture, Sheets &amp; Report)</h2>
        <div id="crmList" style="font-size:13px;color:#94a3b8;">No client processed yet. Click <strong>Run 1-Click Automation</strong> above.</div>
      </div>

      <div class="panel">
        <h2 style="margin:0 0 10px 0;font-size:16px;">3. Generated Report, Outreach Drafts &amp; Omni-Route Push</h2>
        <div id="draftsBox" style="font-size:13px;color:#94a3b8;">Report file, WhatsApp/Evolution payload, Email, SMS, Voice opener, and MoU/SOP appear here after a run.</div>
      </div>
    </div>

    <div class="panel">
      <h2 style="margin:0 0 10px 0;font-size:16px;">4. Auto-Chained Job Queue</h2>
      <div id="jobsList" style="font-size:13px;color:#94a3b8;">Loading jobs...</div>
    </div>
  </div>

  <script>
    let latestDraftJobId = null;

    function renderCrm(clients) {
      const el = document.getElementById('crmList');
      document.getElementById('crmCount').textContent = clients.length;
      if (!clients.length) {
        el.innerHTML = 'No client processed yet. Click <strong>Run 1-Click Automation</strong> above.';
        return;
      }
      el.innerHTML = clients.map(c => `
        <div class="crm-item">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <strong>${c.client_name}</strong>
            <div>
              <span class="pill score">Score ${c.score}/100 • ${c.tier}</span>
              <span class="pill">${c.stage}</span>
            </div>
          </div>
          <div style="font-size:12px;color:#cbd5e1;margin-top:5px;">
            <strong>Target:</strong> ${c.target} (${c.niche}, ${c.region})<br/>
            <strong>Follow-Up:</strong> ${c.follow_up_status} • <strong>Nurture:</strong> ${c.nurture_track}<br/>
            <strong>Sheets Sync:</strong> ${c.sheets_sync?.synced ? 'Synced' : (c.sheets_sync?.reason || 'Local CRM ready')} •
            <a href="${c.report?.url || '#'}" target="_blank">Open Saved Report (${c.report?.filename || 'report.md'})</a>
          </div>
        </div>
      `).join('');
    }

    async function refreshAll() {
      try {
        const [hRes, jRes, cRes] = await Promise.all([fetch('/health'), fetch('/jobs'), fetch('/crm')]);
        const h = await hRes.json();
        const j = await jRes.json();
        const c = await cRes.json();
        document.getElementById('statusLine').textContent =
          `Online • SAFE_MODE=${h.safe_mode} • MOCK_MODE=${h.mock_mode} • CRM Records=${c.count}`;
        document.getElementById('creditCount').textContent = j.credits_remaining;
        document.getElementById('jobCount').textContent = (j.jobs || []).length;
        renderCrm(c.clients || []);

        const jobsEl = document.getElementById('jobsList');
        const jobs = (j.jobs || []).slice().reverse();
        if (!jobs.length) {
          jobsEl.innerHTML = 'No jobs queued yet.';
        } else {
          jobsEl.innerHTML = jobs.map(item => `
            <div class="job-row">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                <div><strong>#${item.id}</strong> ${item.agent_name} <span class="pill">${item.status}</span></div>
                <div style="display:flex;gap:6px;">
                  <button class="btn-sm" onclick="pushJob(${item.id}, 'evolution')">Push WA</button>
                  <button class="btn-sm" onclick="pushJob(${item.id}, 'activepieces')">Push AP</button>
                  <button class="btn-sm" onclick="pushJob(${item.id}, 'vriddhi_8098')">Push :8098</button>
                </div>
              </div>
              <div style="color:#94a3b8;font-size:12px;margin-top:4px;">${item.result?.summary || JSON.stringify(item.payload)}</div>
            </div>
          `).join('');
        }
      } catch (err) {
        document.getElementById('statusLine').textContent = 'Error syncing state: ' + err;
      }
    }

    document.getElementById('resolveForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = document.getElementById('resolveBtn');
      btn.disabled = true;
      btn.textContent = 'Running...';
      try {
        const res = await fetch('/resolve-painpoints', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            client_name: document.getElementById('clientName').value,
            target: document.getElementById('target').value,
            niche: document.getElementById('niche').value,
            region: document.getElementById('region').value,
            has_website: true,
            recipient: document.getElementById('recipient').value,
            channel: document.getElementById('channel').value,
            auto_chain: true,
            credit_cost: 15
          })
        });
        const data = await res.json();
        const plan = data.resolution_plan || {};
        const audit = plan.audit || {};
        const crm = data.crm_record || {};
        const rep = data.report || {};

        document.getElementById('auditSummary').textContent =
          `Client: ${crm.client_name} • Score ${crm.score}/100 (${crm.tier}) • SEO ${audit.seo_score ?? '-'}/100 • AEO ${audit.aeo_score ?? '-'}/100 • GEO ${audit.geo_score ?? '-'}/100 (${audit.html_kb ?? 0} KB, ${audit.response_ms ?? '-'} ms) • Report: ${rep.filename || ''}`;

        document.getElementById('fixesGrid').innerHTML = (plan.pain_points_resolved || []).map(f => `
          <div class="fix-card">
            <div style="font-size:11px;color:#fbbf24;font-weight:700;">${f.channel.toUpperCase()}</div>
            <div style="font-weight:700;margin-top:4px;">${f.pain_point}</div>
            <div style="font-size:12px;color:#cbd5e1;margin-top:4px;">${f.automated_fix}</div>
          </div>
        `).join('');

        const draftSub = (data.chained_jobs || []).find(c => (c.agent || '').includes('Outreach'));
        latestDraftJobId = draftSub ? draftSub.job_id : data.job_id;
        const drafts = plan.outreach_drafts || {};
        const ops = plan.ops_summary || {};
        const cp = plan.campaign_pack || {};

        document.getElementById('draftsBox').innerHTML = `
          <div style="margin-bottom:8px;">
            <strong>Saved Report File:</strong> <a href="${rep.url || '#'}" target="_blank">${rep.url || 'Generated'}</a>
          </div>
          <div><strong style="color:#34d399;">WhatsApp / Evolution Payload:</strong></div>
          <pre>${JSON.stringify(drafts.whatsapp_evolution_payload || {}, null, 2)}</pre>
          <div><strong style="color:#93c5fd;">Email Subject:</strong> ${drafts.email?.subject || ''}</div>
          <pre>${drafts.email?.body || ''}</pre>
          <div><strong style="color:#fbbf24;">SMS:</strong> ${drafts.sms || ''}</div>
          <div style="margin-top:6px;"><strong style="color:#c084fc;">Voice Opener:</strong> ${drafts.voice_call_opener || ''}</div>
          <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn-blue" onclick="pushJob(${latestDraftJobId}, 'evolution')">Approve &amp; Push Evolution API</button>
            <button class="btn-blue" onclick="pushJob(${latestDraftJobId}, 'activepieces')">Approve &amp; Push Activepieces</button>
            <button class="btn-blue" onclick="pushJob(${latestDraftJobId}, 'vriddhi_8098')">Approve &amp; Push :8098</button>
          </div>
          <div style="margin-top:12px;border-top:1px solid #1e293b;padding-top:10px;">
            <strong style="color:#2dd4bf;">MoU, SOP &amp; Nurture Cadence:</strong>
            <ul>${(ops.mou_outline || []).map(x => `<li>${x}</li>`).join('')}</ul>
          </div>
          <div style="margin-top:10px;border-top:1px solid #1e293b;padding-top:8px;">
            <strong style="color:#fbbf24;">3 Ad Hooks:</strong>
            <ul style="margin:5px 0 0 16px;">${(cp.ad_hooks || []).map(h => `<li><strong>${h.headline}:</strong> ${h.primary_text} <em>(${h.cta})</em></li>`).join("")}</ul>
          </div>
          <div style="margin-top:10px;border-top:1px solid #1e293b;padding-top:8px;">
            <strong style="color:#38bdf8;">7-Day Social &amp; Reel Plan:</strong>
            <ul style="margin:5px 0 0 16px;">${(cp.seven_day_content_plan || []).map(d => `<li><strong>${d.day} [${d.format}]:</strong> ${d.hook}</li>`).join("")}</ul>
          </div>
          <div style="margin-top:10px;border-top:1px solid #1e293b;padding-top:8px;">
            <strong style="color:#c084fc;">Inbound Reply Triage:</strong>
            <ul style="margin:5px 0 0 16px;">${(cp.inbound_reply_triage || []).map(r => `<li><strong>${r.intent}:</strong> ${r.auto_action}</li>`).join("")}</ul>
          </div>
        `;
        await refreshAll();
      } finally {
        btn.disabled = false;
        btn.textContent = 'Run 1-Click Automation';
      }
    });

    async function pushJob(id, dest) {
      const res = await fetch(`/jobs/${id}/approve-and-push`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ destination: dest, approved: true })
      });
      const data = await res.json();
      alert(`Job #${id} -> ${dest}\nDelivered: ${data.push_result?.delivered}\nDetail: ${data.push_result?.error || 'HTTP ' + data.push_result?.http_status}`);
      await refreshAll();
    }

    refreshAll();
  </script>
</body>
</html>
"""
