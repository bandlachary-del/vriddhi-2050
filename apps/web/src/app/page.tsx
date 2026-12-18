"use client";

import React, { useEffect, useState } from "react";

interface AgentItem {
  id: number;
  name: string;
  skills: string[];
}

interface JobItem {
  id: number;
  agent_id: number;
  agent_name: string;
  status: string;
  credit_cost: number;
  payload: Record<string, unknown>;
  result?: Record<string, unknown>;
  error?: string | null;
}

interface PainPointFix {
  pain_point: string;
  automated_fix: string;
  channel: string;
}

interface OutreachDrafts {
  approval_required?: boolean;
  whatsapp_evolution_payload?: { number?: string; text?: string; approval_status?: string };
  email?: { subject?: string; body?: string };
  sms?: string;
  voice_call_opener?: string;
}

interface OpsSummary {
  client_target?: string;
  niche?: string;
  region?: string;
  mou_outline?: string[];
  sop_steps?: string[];
  reporting_schedule?: string[];
}

const API_BASE = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL || "http://127.0.0.1:8097";

export default function Vriddhi2050Dashboard() {
  const [agents, setAgents] = useState<AgentItem[]>([]);
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [credits, setCredits] = useState<number>(1000);
  const [statusNote, setStatusNote] = useState<string>("Connecting to orchestrator...");

  const [clientTarget, setClientTarget] = useState<string>("https://yuvaedu.org");
  const [clientNiche, setClientNiche] = useState<string>("Education & Admissions");
  const [clientRegion, setClientRegion] = useState<string>("India");
  const [hasWebsite, setHasWebsite] = useState<boolean>(true);
  const [recipient, setRecipient] = useState<string>("+918121921246");
  const [destination, setDestination] = useState<string>("evolution");
  const [activeJobId, setActiveJobId] = useState<number | null>(null);
  const [resolving, setResolving] = useState<boolean>(false);

  const [resolutionFixes, setResolutionFixes] = useState<PainPointFix[]>([]);
  const [auditMeta, setAuditMeta] = useState<Record<string, unknown> | null>(null);
  const [drafts, setDrafts] = useState<OutreachDrafts | null>(null);
  const [opsSummary, setOpsSummary] = useState<OpsSummary | null>(null);

  async function refreshState() {
    try {
      const [hRes, aRes, jRes] = await Promise.all([
        fetch(`${API_BASE}/health`),
        fetch(`${API_BASE}/agents`),
        fetch(`${API_BASE}/jobs`),
      ]);
      if (hRes.ok) {
        const hData = await hRes.json();
        setStatusNote(
          `Connected to ${API_BASE} • SAFE_MODE=${String(hData.safe_mode)} • MOCK_MODE=${String(hData.mock_mode)}`
        );
      }
      if (aRes.ok) {
        const aData = await aRes.json();
        setAgents(aData.agents || []);
      }
      if (jRes.ok) {
        const jData = await jRes.json();
        setJobs(jData.jobs || []);
        setCredits(jData.credits_remaining ?? 1000);
      }
    } catch {
      setStatusNote(`Orchestrator offline at ${API_BASE} — run ./start_vriddhi_2050.sh`);
    }
  }

  useEffect(() => {
    refreshState();
  }, []);

  async function handleResolvePainPoints(e: React.FormEvent) {
    e.preventDefault();
    setResolving(true);
    try {
      const res = await fetch(`${API_BASE}/resolve-painpoints`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          target: clientTarget,
          niche: clientNiche,
          region: clientRegion,
          has_website: hasWebsite,
          recipient,
          auto_chain: true,
          credit_cost: 15,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setStatusNote(`Error: ${data.detail || "Failed to resolve pain points"}`);
      } else {
        const draftJob = (data.chained_jobs || []).find((c: { agent?: string }) =>
          (c.agent || "").toLowerCase().includes("outreach")
        );
        setActiveJobId(draftJob?.job_id ?? data.job_id ?? null);
        setResolutionFixes(data.resolution_plan?.pain_points_resolved || []);
        setAuditMeta(data.resolution_plan?.audit || null);
        setDrafts(data.resolution_plan?.outreach_drafts || null);
        setOpsSummary(data.resolution_plan?.ops_summary || null);
        setStatusNote(
          `Auto-chained Job #${data.job_id} + ${(data.chained_jobs || []).length} sub-steps for ${clientTarget}`
        );
        await refreshState();
      }
    } catch {
      setStatusNote(`Could not reach ${API_BASE}/resolve-painpoints`);
    } finally {
      setResolving(false);
    }
  }

  async function handleApproveAndPush(jobId: number) {
    const res = await fetch(`${API_BASE}/jobs/${jobId}/approve-and-push`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ destination, approved: true }),
    });
    const data = await res.json();
    const delivered = Boolean(data.push_result?.delivered);
    setStatusNote(
      `Job #${jobId} -> ${destination}: ${delivered ? "Delivered" : "Previewed/Offline"} (${
        data.push_result?.error || `HTTP ${data.push_result?.http_status ?? "ok"}`
      })`
    );
    await refreshState();
  }

  return (
    <main style={{ maxWidth: 1240, margin: "0 auto", padding: 24, fontFamily: "system-ui, sans-serif" }}>
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 12,
          marginBottom: 20,
        }}
      >
        <div>
          <h1 style={{ margin: 0, fontSize: 24 }}>VRIDDHI 2050 — One-Place Pain-Point Automation OS</h1>
          <p style={{ margin: "4px 0 0", color: "#9ca3af", fontSize: 13 }}>{statusNote}</p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <div style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 8, padding: "8px 14px" }}>
            <div style={{ fontSize: 11, color: "#9ca3af" }}>AGENTS</div>
            <div style={{ fontSize: 17, fontWeight: 700 }}>{agents.length || 12} Online</div>
          </div>
          <div style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 8, padding: "8px 14px" }}>
            <div style={{ fontSize: 11, color: "#9ca3af" }}>CREDITS</div>
            <div style={{ fontSize: 17, fontWeight: 700, color: "#34d399" }}>{credits}</div>
          </div>
          <div style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 8, padding: "8px 14px" }}>
            <div style={{ fontSize: 11, color: "#9ca3af" }}>JOBS</div>
            <div style={{ fontSize: 17, fontWeight: 700 }}>{jobs.length}</div>
          </div>
        </div>
      </header>

      <section
        style={{
          background: "#111827",
          border: "1px solid #0f766e",
          borderRadius: 10,
          padding: 16,
          marginBottom: 18,
        }}
      >
        <h2 style={{ marginTop: 0, fontSize: 16, color: "#2dd4bf" }}>
          1. One-Place Client Pain-Point Resolver &amp; Auto-Chain Engine
        </h2>
        <form
          onSubmit={handleResolvePainPoints}
          style={{ display: "grid", gridTemplateColumns: "2fr 1.2fr 0.9fr 0.9fr 1.1fr auto", gap: 8 }}
        >
          <input
            value={clientTarget}
            onChange={(e) => setClientTarget(e.target.value)}
            placeholder="https://client-domain.com"
            required
            style={{ padding: 9, borderRadius: 6, border: "1px solid #374151", background: "#0b1120", color: "#fff" }}
          />
          <input
            value={clientNiche}
            onChange={(e) => setClientNiche(e.target.value)}
            placeholder="Niche"
            style={{ padding: 9, borderRadius: 6, border: "1px solid #374151", background: "#0b1120", color: "#fff" }}
          />
          <select
            value={clientRegion}
            onChange={(e) => setClientRegion(e.target.value)}
            style={{ padding: 9, borderRadius: 6, border: "1px solid #374151", background: "#0b1120", color: "#fff" }}
          >
            <option value="India">India</option>
            <option value="UAE">UAE</option>
            <option value="UK">UK</option>
            <option value="USA">USA</option>
          </select>
          <select
            value={hasWebsite ? "yes" : "no"}
            onChange={(e) => setHasWebsite(e.target.value === "yes")}
            style={{ padding: 9, borderRadius: 6, border: "1px solid #374151", background: "#0b1120", color: "#fff" }}
          >
            <option value="yes">Has Website</option>
            <option value="no">No Website</option>
          </select>
          <input
            value={recipient}
            onChange={(e) => setRecipient(e.target.value)}
            placeholder="+918121921246"
            style={{ padding: 9, borderRadius: 6, border: "1px solid #374151", background: "#0b1120", color: "#fff" }}
          />
          <button
            type="submit"
            disabled={resolving}
            style={{
              padding: "9px 14px",
              borderRadius: 6,
              border: 0,
              background: "#10b981",
              color: "#052e16",
              fontWeight: 700,
              cursor: "pointer",
            }}
          >
            {resolving ? "Running..." : "Auto-Resolve"}
          </button>
        </form>

        {auditMeta && (
          <div style={{ marginTop: 10, fontSize: 12, color: "#93c5fd" }}>
            Audit ({String(auditMeta.mode)}): SEO {String(auditMeta.seo_score ?? "-")}/100 • AEO{" "}
            {String(auditMeta.aeo_score ?? "-")}/100 • HTTP {String(auditMeta.http_status ?? "N/A")}
          </div>
        )}

        {resolutionFixes.length > 0 && (
          <div style={{ marginTop: 12, display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 10 }}>
            {resolutionFixes.map((item, idx) => (
              <div key={idx} style={{ background: "#0b1120", border: "1px solid #1f2937", borderRadius: 8, padding: 12 }}>
                <div style={{ fontSize: 11, color: "#fbbf24", fontWeight: 700 }}>{item.channel.toUpperCase()}</div>
                <div style={{ fontSize: 13, fontWeight: 700, marginTop: 4 }}>{item.pain_point}</div>
                <div style={{ fontSize: 12, color: "#d1d5db", marginTop: 4 }}>{item.automated_fix}</div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", gap: 16 }}>
        <div style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 10, padding: 16 }}>
          <h2 style={{ marginTop: 0, fontSize: 16 }}>2. Safe-Mode Outreach Drafts &amp; Approve/Push</h2>
          {!drafts ? (
            <p style={{ color: "#9ca3af", fontSize: 13 }}>Run Auto-Resolve above to generate WA, Email, SMS &amp; Voice drafts.</p>
          ) : (
            <div style={{ fontSize: 12, display: "flex", flexDirection: "column", gap: 10 }}>
              <div>
                <strong style={{ color: "#34d399" }}>WhatsApp / Evolution Payload:</strong>
                <pre style={{ background: "#0b1120", padding: 8, borderRadius: 6, overflowX: "auto", margin: "4px 0" }}>
                  {JSON.stringify(drafts.whatsapp_evolution_payload, null, 2)}
                </pre>
              </div>
              <div>
                <strong style={{ color: "#93c5fd" }}>Email Subject:</strong> {drafts.email?.subject}
                <div style={{ color: "#d1d5db", marginTop: 2 }}>{drafts.email?.body}</div>
              </div>
              <div>
                <strong style={{ color: "#fbbf24" }}>SMS:</strong> {drafts.sms}
              </div>
              <div>
                <strong style={{ color: "#c084fc" }}>Voice Call Opener:</strong> {drafts.voice_call_opener}
              </div>
              <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 4 }}>
                <select
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                  style={{ padding: 7, borderRadius: 6, border: "1px solid #374151", background: "#0b1120", color: "#fff" }}
                >
                  <option value="evolution">Evolution API</option>
                  <option value="activepieces">Activepieces Webhook</option>
                  <option value="vriddhi_8098">Legacy :8098</option>
                </select>
                <button
                  onClick={() => activeJobId && handleApproveAndPush(activeJobId)}
                  disabled={!activeJobId}
                  style={{
                    padding: "7px 12px",
                    borderRadius: 6,
                    border: 0,
                    background: "#2563eb",
                    color: "#fff",
                    fontWeight: 600,
                    cursor: "pointer",
                  }}
                >
                  Approve &amp; Push {activeJobId ? `(Job #${activeJobId})` : ""}
                </button>
              </div>
            </div>
          )}

          {opsSummary && (
            <div style={{ marginTop: 14, paddingTop: 12, borderTop: "1px solid #1f2937", fontSize: 12 }}>
              <strong style={{ color: "#2dd4bf" }}>MoU, SOP &amp; Reporting Cadence:</strong>
              <ul style={{ margin: "6px 0 0 18px", color: "#d1d5db" }}>
                {(opsSummary.mou_outline || []).map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 10, padding: 16 }}>
          <h2 style={{ marginTop: 0, fontSize: 16 }}>3. Auto-Chained Job Feed &amp; Push Controls</h2>
          {jobs.length === 0 ? (
            <p style={{ color: "#9ca3af", fontSize: 13 }}>No jobs queued yet.</p>
          ) : (
            jobs.map((j) => (
              <div key={j.id} style={{ borderBottom: "1px solid #1f2937", padding: "8px 0", fontSize: 13 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <div>
                    <strong>#{j.id}</strong> {j.agent_name} — <span style={{ color: "#34d399" }}>{j.status}</span>
                  </div>
                  <button
                    onClick={() => handleApproveAndPush(j.id)}
                    style={{
                      padding: "4px 9px",
                      borderRadius: 5,
                      border: "1px solid #374151",
                      background: "#1f2937",
                      color: "#fff",
                      cursor: "pointer",
                      fontSize: 11,
                    }}
                  >
                    Approve &amp; Push
                  </button>
                </div>
                {j.result && Object.keys(j.result).length > 0 && (
                  <div style={{ marginTop: 4, fontSize: 12, color: "#9ca3af" }}>
                    {String(j.result.summary ?? "")}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </section>
    </main>
  );
}
