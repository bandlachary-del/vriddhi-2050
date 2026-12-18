import json as _json
import os
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field
from adapters import build_gmb_lead_profile, build_viral_video_pipeline, push_approved_artifact, resolve_client_painpoints, VRIDDHI_COMPONENT_CATALOG, build_or_modify_client_website, run_marketing_skill_command
from agents_registry import AGENTS_2050
from crm_automation import compute_lead_score, sync_to_google_sheets, write_client_report
from state_machine import VriddhiStateEngine
from ui_html import DASHBOARD_HTML

SAFE_MODE = os.getenv("SAFE_MODE", "true").lower() == "true"
MOCK_MODE = os.getenv("MOCK_MODE", "false").lower() == "true"
ROOT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = os.getenv(
    "VRIDDHI_SQLITE_PATH",
    str(ROOT_DIR / "infra" / "db" / "vriddhi_2050.sqlite3"),
)
REPORTS_DIR = Path(os.getenv("VRIDDHI_REPORTS_DIR", str(ROOT_DIR / "reports")))

app = FastAPI(title="Vriddhi 2050 One-Place Automation Orchestrator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = VriddhiStateEngine(
    initial_credits=1000,
    safe_mode=SAFE_MODE,
    mock_mode=MOCK_MODE,
    db_path=DEFAULT_DB_PATH,
)

CRM_CLIENTS: list[dict] = []


class JobRequest(BaseModel):
    agent_id: int
    payload: dict = Field(default_factory=dict)
    credit_cost: int = Field(default=5, ge=0)


class OmniRouteEvent(BaseModel):
    channel: str
    recipient: str
    message: str
    campaign_type: str = "outreach"
    metadata: dict = Field(default_factory=dict)


class PainPointRequest(BaseModel):
    client_name: str = ""
    gmb_name: str = ""
    target: str = ""
    niche: str = "General Business"
    region: str = "India"
    has_website: bool = True
    rating: float | None = None
    reviews_count: int | None = None
    recipient: str = "+918121921246"
    channel: str = "whatsapp"
    auto_chain: bool = True
    credit_cost: int = Field(default=15, ge=0)


class ApprovePushRequest(BaseModel):
    destination: str = "evolution"
    approved: bool = True


@app.get("/", response_class=HTMLResponse)
def home():
    return DASHBOARD_HTML


@app.get("/health")
def health():
    return {
        "status": "ok",
        "safe_mode": engine.safe_mode,
        "mock_mode": engine.mock_mode,
        "agents_count": len(AGENTS_2050),
        "credits_remaining": engine.credits_remaining,
        "jobs_count": len(engine.jobs),
        "audit_events_count": len(engine.audit_events),
        "crm_clients_count": len(CRM_CLIENTS),
    }


@app.get("/agents")
def list_agents():
    return {"agents": AGENTS_2050}


@app.get("/crm")
def get_crm():
    return {"clients": CRM_CLIENTS, "count": len(CRM_CLIENTS)}


@app.get("/reports/{filename}", response_class=PlainTextResponse)
def read_report(filename: str):
    safe_name = Path(filename).name
    target_file = REPORTS_DIR / safe_name
    if not target_file.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return target_file.read_text(encoding="utf-8")


@app.post("/jobs")
def create_job(req: JobRequest):
    agent = next((a for a in AGENTS_2050 if a["id"] == req.agent_id), None)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Unknown agent_id: {req.agent_id}")
    try:
        job = engine.enqueue_job(agent=agent, payload=req.payload, credit_cost=req.credit_cost)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "id": job.id,
        "agent_id": job.agent_id,
        "agent_name": job.agent_name,
        "status": job.status.value,
        "safe_mode": job.safe_mode,
        "mock_mode": job.mock_mode,
        "credits_reserved": job.credit_cost,
        "credits_remaining": engine.credits_remaining,
        "payload": job.payload,
    }


@app.post("/jobs/{job_id}/run")
def run_job(job_id: int, force_fail: bool = False):
    try:
        job = engine.execute_step(job_id=job_id, force_fail=force_fail)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": job.id,
        "status": job.status.value,
        "result": job.result,
        "error": job.error,
        "credits_remaining": engine.credits_remaining,
    }


@app.post("/jobs/{job_id}/approve-and-push")
def approve_and_push(job_id: int, req: ApprovePushRequest):
    try:
        job = engine.get_job(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if not req.approved:
        raise HTTPException(status_code=400, detail="approval_required_before_push")

    draft_data = (
        job.result.get("outreach_drafts")
        or job.payload
        or {"target": job.payload.get("target", "")}
    )
    push_outcome = push_approved_artifact(
        destination=req.destination,
        payload={
            "data": draft_data,
            "evolution_base_url": os.getenv("EVOLUTION_API_URL", "http://127.0.0.1:8081"),
            "evolution_instance": os.getenv("EVOLUTION_INSTANCE", "vriddhi"),
            "evolution_api_key": os.getenv("EVOLUTION_API_KEY", ""),
            "activepieces_webhook_url": os.getenv(
                "ACTIVEPIECES_WEBHOOK_URL", "http://127.0.0.1:8080/api/v1/webhooks/vriddhi"
            ),
            "legacy_8098_url": os.getenv("VRIDDHI_8098_URL", "http://127.0.0.1:8098"),
        },
    )
    updated = engine.mark_pushed(job_id=job_id, push_result=push_outcome)
    return {
        "job_id": updated.id,
        "status": updated.status.value,
        "push_result": push_outcome,
        "credits_remaining": engine.credits_remaining,
    }


@app.post("/omni-route/dispatch")
def omni_route_dispatch(event: OmniRouteEvent):
    agent = next(a for a in AGENTS_2050 if a["id"] == 7)
    try:
        job = engine.enqueue_job(
            agent=agent,
            payload={
                "channel": event.channel,
                "recipient": event.recipient,
                "message": event.message,
                "campaign_type": event.campaign_type,
                "metadata": event.metadata,
            },
            credit_cost=2,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": job.id,
        "status": job.status.value,
        "safe_mode": engine.safe_mode,
        "mock_mode": engine.mock_mode,
        "channel": event.channel,
        "credits_remaining": engine.credits_remaining,
    }


@app.post("/resolve-painpoints")
def resolve_painpoints(req: PainPointRequest):
    agent = next(a for a in AGENTS_2050 if a["id"] == 2)
    audit_agent = next(a for a in AGENTS_2050 if a["id"] == 4)
    outreach_agent = next(a for a in AGENTS_2050 if a["id"] == 7)
    ops_agent = next(a for a in AGENTS_2050 if a["id"] == 12)

    effective_target = req.target.strip() or f"gmb://{req.gmb_name.strip() or 'lead'}"
    client_label = (
        req.client_name.strip()
        or req.gmb_name.strip()
        or effective_target.replace("https://", "").replace("http://", "").replace("gmb://", "").split("/")[0]
    )

    try:
        gmb_profile = build_gmb_lead_profile(
            target=effective_target,
            niche=req.niche,
            region=req.region,
            gmb_name=req.gmb_name,
            rating=req.rating,
            reviews_count=req.reviews_count,
            has_website=req.has_website,
        )
        plan = resolve_client_painpoints(
            target=effective_target,
            niche=req.niche,
            region=req.region,
            has_website=req.has_website,
            recipient=req.recipient,
            mock_mode=engine.mock_mode if req.has_website and req.target.strip().startswith(("http://", "https://")) else True,
        )
        plan["gmb_profile"] = gmb_profile
        scoring = compute_lead_score(audit=plan["audit"], has_website=req.has_website)
        report_meta = write_client_report(
            reports_dir=REPORTS_DIR,
            client_name=client_label,
            target=req.target,
            niche=req.niche,
            region=req.region,
            crm_record=scoring,
            pain_points=plan["pain_points_resolved"],
            drafts=plan["outreach_drafts"],
            ops_summary=plan["ops_summary"],
            campaign_pack={**(plan.get("campaign_pack") or {}), "funnel_stages": (plan.get("funnel_map") or {}).get("stages", [])},
        )

        sheet_row = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "client_name": client_label,
            "target": req.target,
            "niche": req.niche,
            "region": req.region,
            "lead_score": scoring["score"],
            "tier": scoring["tier"],
            "stage": scoring["stage"],
            "follow_up_status": scoring["follow_up_status"],
            "nurture_track": scoring["nurture_track"],
            "recipient": req.recipient,
            "channel": req.channel,
            "report_url": report_meta["url"],
        }
        sheets_sync = sync_to_google_sheets(
            webhook_url=os.getenv("GOOGLE_SHEETS_WEBHOOK_URL", ""),
            row_data=sheet_row,
        )

        primary_job = engine.enqueue_job(
            agent=agent,
            payload={
                "client_name": client_label,
                "target": req.target,
                "niche": req.niche,
                "region": req.region,
                "has_website": req.has_website,
                "recipient": req.recipient,
                "channel": req.channel,
            },
            credit_cost=req.credit_cost,
            initial_result={
                "summary": f"Client '{client_label}' scored {scoring['score']}/100 ({scoring['tier']}) • Report: {report_meta['url']}",
                "outreach_drafts": plan["outreach_drafts"],
                "ops_summary": plan["ops_summary"],
                "report": report_meta,
                "sheets_sync": sheets_sync,
            },
        )

        chained_jobs = []
        if req.auto_chain:
            audit_job = engine.enqueue_job(
                agent=audit_agent,
                payload={"target": req.target, "niche": req.niche, "region": req.region},
                credit_cost=0,
                initial_result={
                    "summary": f"Audit SEO {plan['audit'].get('seo_score')}/100 • AEO {plan['audit'].get('aeo_score')}/100 • GEO {plan['audit'].get('geo_score')}/100 for {req.target}",
                    "inspection": plan["audit"],
                },
            )
            draft_job = engine.enqueue_job(
                agent=outreach_agent,
                payload={
                    "target": req.target,
                    "recipient": req.recipient,
                    "channel": req.channel,
                    "approval_required": engine.safe_mode,
                },
                credit_cost=0,
                initial_result={
                    "summary": f"Queued {req.channel.upper()} follow-up & nurture draft for {client_label} (SAFE_MODE)",
                    "outreach_drafts": plan["outreach_drafts"],
                },
            )
            ops_job = engine.enqueue_job(
                agent=ops_agent,
                payload={"target": req.target, "niche": req.niche, "region": req.region},
                credit_cost=0,
                initial_result={
                    "summary": f"Generated report {report_meta['filename']} + MoU/SOP cadence for {client_label}",
                    "ops_summary": plan["ops_summary"],
                    "report": report_meta,
                },
            )
            chained_jobs = [
                {"job_id": audit_job.id, "agent": audit_job.agent_name, "status": audit_job.status.value},
                {"job_id": draft_job.id, "agent": draft_job.agent_name, "status": draft_job.status.value},
                {"job_id": ops_job.id, "agent": ops_job.agent_name, "status": ops_job.status.value},
            ]

        existing_idx = next(
            (
                i for i, c in enumerate(CRM_CLIENTS)
                if c.get("client_name", "").strip().lower() == client_label.strip().lower()
                and c.get("target", "").strip().lower() == req.target.strip().lower()
            ),
            None,
        )
        prev_memory = CRM_CLIENTS[existing_idx].get("customer_memory", []) if existing_idx is not None else []
        prev_timeline = CRM_CLIENTS[existing_idx].get("timeline", []) if existing_idx is not None else []
        if existing_idx is not None:
            CRM_CLIENTS.pop(existing_idx)

        new_entry = {
            "client_name": client_label,
            "target": req.target,
            "niche": req.niche,
            "region": req.region,
            "recipient": req.recipient,
            "channel": req.channel,
            "score": scoring["score"],
            "tier": scoring["tier"],
            "stage": scoring["stage"],
            "follow_up_status": scoring["follow_up_status"],
            "nurture_track": scoring["nurture_track"],
            "pain_points_count": len(plan["pain_points_resolved"]),
            "customer_memory": prev_memory,
            "report": report_meta,
            "sheets_sync": sheets_sync,
            "draft_job_id": chained_jobs[1]["job_id"] if len(chained_jobs) > 1 else primary_job.id,
            "next_follow_up": "24h — Review & approve safe-mode outreach draft",
            "timeline": prev_timeline + [
                f"Audited {req.target} (SEO {plan['audit'].get('seo_score')}/100, AEO {plan['audit'].get('aeo_score')}/100, GEO {plan['audit'].get('geo_score')}/100)",
                f"Scored {scoring['score']}/100 ({scoring['tier']}) -> {scoring['stage']}",
                f"Prepared {req.channel.upper()} / Email / SMS / Voice drafts + report {report_meta['filename']} (pending approval)",
            ],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        CRM_CLIENTS.insert(0, new_entry)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": primary_job.id,
        "chained_jobs": chained_jobs,
        "status": primary_job.status.value,
        "safe_mode": engine.safe_mode,
        "credits_remaining": engine.credits_remaining,
        "crm_record": CRM_CLIENTS[0],
        "report": report_meta,
        "sheets_sync": sheets_sync,
        "resolution_plan": plan,
    }



class LeadImportItem(BaseModel):
    business_name: str
    website: str = ""
    email: str = ""
    phone: str = "+918121921246"
    niche: str = "General Business"
    region: str = "India"
    fit_score: int = 75
    rating: float | None = None
    reviews_count: int | None = None
    buying_signals: list[str] = Field(default_factory=list)


class BatchLeadIngestRequest(BaseModel):
    source: str = "leadsagent_or_gmb"
    leads: list[LeadImportItem]
    auto_resolve_top_n: int = Field(default=3, ge=0, le=25)


class VideoPipelineRequest(BaseModel):
    topic: str
    niche: str = "General Business"
    region: str = "India"
    platform: str = "Instagram Reels / YouTube Shorts"
    target_url: str = ""
    credit_cost: int = Field(default=5, ge=0)


@app.post("/ingest-leads")
def ingest_leads(req: BatchLeadIngestRequest):
    """Batch-ingest leads from LeadsAgent, GMB scraper, or CSV/JSON exports into segregated CRM."""
    sorted_leads = sorted(req.leads, key=lambda x: x.fit_score, reverse=True)
    ingested = []
    auto_resolved_count = 0

    for idx, item in enumerate(sorted_leads):
        has_site = bool(item.website.strip())
        if idx < req.auto_resolve_top_n:
            res = resolve_painpoints(
                PainPointRequest(
                    client_name=item.business_name,
                    gmb_name=item.business_name,
                    target=item.website.strip(),
                    niche=item.niche,
                    region=item.region,
                    has_website=has_site,
                    rating=item.rating,
                    reviews_count=item.reviews_count,
                    recipient=item.phone or "+918121921246",
                    channel="whatsapp",
                    auto_chain=True,
                    credit_cost=5,
                )
            )
            auto_resolved_count += 1
            ingested.append(
                {
                    "business_name": item.business_name,
                    "mode": "full_auto_resolved",
                    "job_id": res["job_id"],
                    "crm_score": res["crm_record"]["score"],
                    "report_url": res["report"]["url"],
                }
            )
        else:
            tier = "High-Intent Priority" if item.fit_score >= 75 else "Warm Growth Opportunity"
            record = {
                "client_name": item.business_name,
                "target": item.website.strip() or f"gmb://{item.business_name}",
                "niche": item.niche,
                "region": item.region,
                "recipient": item.phone or item.email or "N/A",
                "channel": "whatsapp" if item.phone else "email",
                "score": item.fit_score,
                "tier": tier,
                "stage": f"Imported ({req.source})",
                "follow_up_status": "Queued for Audit / Outreach",
                "nurture_track": "7-Day Multi-Touch Sequence",
                "pain_points_count": 0 if has_site else 1,
                "report": {"filename": "pending_audit.md", "url": "#"},
                "sheets_sync": {"synced": False, "reason": "Queued in CRM"},
                "next_follow_up": "Today — Run 1-Click Audit",
                "timeline": [
                    f"Imported from {req.source} (fit_score={item.fit_score}, signals={', '.join(item.buying_signals) or 'none'})"
                ],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            CRM_CLIENTS.insert(0, record)
            ingested.append({"business_name": item.business_name, "mode": "crm_staged", "crm_score": item.fit_score})

    return {
        "source": req.source,
        "total_received": len(req.leads),
        "auto_resolved": auto_resolved_count,
        "ingested": ingested,
        "credits_remaining": engine.credits_remaining,
    }


@app.post("/video-pipeline/generate")
def generate_video_pipeline(req: VideoPipelineRequest):
    """Generate a repeatable vertical video script, NanoBanana/VEO3 prompts, and safe-mode queue job."""
    agent = next(a for a in AGENTS_2050 if a["id"] == 8)
    video_pack = build_viral_video_pipeline(
        topic=req.topic,
        niche=req.niche,
        region=req.region,
        platform=req.platform,
        target_url=req.target_url,
    )
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"video-script-{ts}.md"
    lines = [
        f"# Vriddhi Viral Video Script & Prompts: {video_pack['topic']}",
        f"- **Niche / Region:** {video_pack['niche']} | {video_pack['region']}",
        f"- **Platform:** {video_pack['platform']}",
        f"- **Hook:** {video_pack['hook']}",
        "",
        "## Scene-by-Scene Breakdown (NanoBanana + VEO3)",
    ]
    for s in video_pack["scenes"]:
        lines.append(f"### Scene {s['scene']} ({s['duration_sec']}s)")
        lines.append(f"- **Voiceover:** {s['voiceover']}")
        lines.append(f"- **NanoBanana Image Prompt:** {s['image_prompt_nanobanana']}")
        lines.append(f"- **VEO3 Video Prompt:** {s['video_prompt_veo3']}")
    lines.extend(["", "## Social Caption", video_pack["caption"]])
    (REPORTS_DIR / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")

    try:
        job = engine.enqueue_job(
            agent=agent,
            payload=req.model_dump(),
            credit_cost=req.credit_cost,
            initial_result={
                "summary": f"Generated 3-scene video script & NanoBanana/VEO3 prompts -> /reports/{filename}",
                "video_pack": video_pack,
                "report_url": f"/reports/{filename}",
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": job.id,
        "status": job.status.value,
        "report_url": f"/reports/{filename}",
        "video_pack": video_pack,
        "credits_remaining": engine.credits_remaining,
    }



class CrmInteractionEvent(BaseModel):
    channel: str = "voice_receptionist"  # voice_receptionist | whatsapp | email | web_chat
    caller_name: str
    phone_or_email: str
    niche: str = "Healthcare / Clinic"
    region: str = "India"
    service_needed: str
    memory_note: str = ""
    outcome: str = "Consultation Requested"
    score_delta: int = 12


@app.post("/crm/interaction")
def log_crm_interaction(event: CrmInteractionEvent):
    """Auto-fill or update CRM contact, customer memory, lead score, and stage from Voice/WA/Web."""
    now_iso = datetime.now(timezone.utc).isoformat()
    key = event.phone_or_email.strip().lower()
    existing = next(
        (
            c for c in CRM_CLIENTS
            if c.get("recipient", "").strip().lower() == key
            or c.get("client_name", "").strip().lower() == event.caller_name.strip().lower()
        ),
        None,
    )

    entry_line = f"[{event.channel.upper()}] {event.outcome}: {event.service_needed}"
    if event.memory_note.strip():
        entry_line += f" (Memory: {event.memory_note.strip()})"

    if existing:
        existing["score"] = min(99, int(existing.get("score", 60)) + event.score_delta)
        existing["tier"] = "Hot Lead (Active Reply)" if existing["score"] >= 80 else existing.get("tier", "Warm Lead")
        existing["stage"] = f"Engaged — {event.outcome}"
        existing["follow_up_status"] = "Callback / Confirmation Queued (SAFE_MODE)"
        existing["next_follow_up"] = f"Within 2 hours — Follow up on {event.service_needed}"
        memories = existing.setdefault("customer_memory", [])
        if event.memory_note.strip():
            memories.append(event.memory_note.strip())
        existing.setdefault("timeline", []).append(entry_line)
        existing["updated_at"] = now_iso
        record = existing
        action = "updated_existing_contact"
    else:
        score = min(98, 68 + event.score_delta)
        record = {
            "client_name": event.caller_name.strip(),
            "target": f"inbound://{event.channel}",
            "niche": event.niche,
            "region": event.region,
            "recipient": event.phone_or_email.strip(),
            "channel": event.channel,
            "score": score,
            "tier": "Hot Lead (Active Reply)" if score >= 80 else "Warm Growth Opportunity",
            "stage": f"Captured — {event.outcome}",
            "follow_up_status": "Callback / Confirmation Queued (SAFE_MODE)",
            "nurture_track": "AI Receptionist Instant Callback + WhatsApp Summary",
            "pain_points_count": 1,
            "customer_memory": [event.memory_note.strip()] if event.memory_note.strip() else [event.service_needed],
            "report": {"filename": "inbound_capture.md", "url": "#"},
            "sheets_sync": sync_to_google_sheets(
                webhook_url=os.getenv("GOOGLE_SHEETS_WEBHOOK_URL", ""),
                row_data={
                    "timestamp_utc": now_iso,
                    "client_name": event.caller_name.strip(),
                    "target": f"inbound://{event.channel}",
                    "niche": event.niche,
                    "region": event.region,
                    "lead_score": score,
                    "tier": "Hot Lead (Active Reply)" if score >= 80 else "Warm Growth Opportunity",
                    "stage": f"Captured — {event.outcome}",
                    "follow_up_status": "Callback / Confirmation Queued (SAFE_MODE)",
                    "nurture_track": "AI Receptionist Instant Callback + WhatsApp Summary",
                    "recipient": event.phone_or_email.strip(),
                    "channel": event.channel,
                    "report_url": "",
                },
            ),
            "next_follow_up": f"Within 2 hours — Follow up on {event.service_needed}",
            "timeline": [entry_line],
            "updated_at": now_iso,
        }
        CRM_CLIENTS.insert(0, record)
        action = "created_new_contact"

    agent = next(a for a in AGENTS_2050 if a["id"] == 6)
    job = engine.enqueue_job(
        agent=agent,
        payload=event.model_dump(),
        credit_cost=0,
        initial_result={
            "summary": f"{action}: {record['client_name']} -> {record['stage']} (Score {record['score']}/100)",
            "crm_record": record,
        },
    )
    return {"action": action, "job_id": job.id, "crm_record": record}



DEFAULT_CLIENT_ROSTER: list[dict[str, Any]] = [
    {
        "client_name": "Yuva Educational Institutions (Dilsukhnagar • Vanasthalipuram • Keesara)",
        "gmb_name": "Yuva Junior College",
        "target": "https://yuvaedu.org",
        "niche": "Education & Admissions",
        "region": "Hyderabad, Telangana, India",
        "has_website": True,
        "rating": 4.6,
        "reviews_count": 140,
        "recipient": "+918121921246",
        "channel": "whatsapp",
        "video_topic": "2027-2028 Admissions Open — Intermediate MPC, BiPC, MEC, CEC & IIT/NEET/NDA Coaching",
    },
    {
        "client_name": "Unison Group of Schools (Amberpet • Chandrayan Gutta)",
        "gmb_name": "Unison Group of Schools",
        "target": "https://unisongroupofschools.com",
        "niche": "K-12 School Admissions",
        "region": "Hyderabad, Telangana, India",
        "has_website": True,
        "rating": 4.4,
        "reviews_count": 68,
        "recipient": "+918121921246",
        "channel": "whatsapp",
        "video_topic": "Admissions Open 2027-2028 — Holistic CBSE/State Curriculum & Campus Tour",
    },
    {
        "client_name": "Radiant by Science (Dr. Yamini Clinic)",
        "gmb_name": "Radiant by Science Clinic",
        "target": "",
        "niche": "Healthcare / Aesthetic & Dermatology Clinic",
        "region": "Hyderabad, Telangana, India",
        "has_website": False,
        "rating": 4.8,
        "reviews_count": 34,
        "recipient": "+918121921246",
        "channel": "whatsapp",
        "video_topic": "Evidence-Based Skin & Hair Treatments — Book Your Consultation at Radiant by Science",
    },
    {
        "client_name": "RegNews.in & Property Pulse (Proppuls.in / REGTV)",
        "gmb_name": "RegNews & Property Pulse",
        "target": "https://regnews.in",
        "niche": "Real Estate Media & Portals",
        "region": "Hyderabad, Telangana, India",
        "has_website": True,
        "rating": 4.5,
        "reviews_count": 52,
        "recipient": "+918121921246",
        "channel": "email",
        "video_topic": "Hyderabad Real Estate & TG RERA Market Insights — Featured Developer Spotlight",
    },
    {
        "client_name": "Dubai High-Intent Real Estate & Clinics Pipeline",
        "gmb_name": "Dubai Prime Realty & Wellness",
        "target": "",
        "niche": "Real Estate & Healthcare",
        "region": "Dubai, UAE",
        "has_website": False,
        "rating": 4.2,
        "reviews_count": 21,
        "recipient": "+918121921246",
        "channel": "whatsapp",
        "video_topic": "Instant WhatsApp & AI Voice Lead Capture for Dubai Real Estate & Clinics",
    },
]


class RunAllClientsRequest(BaseModel):
    include_video_packs: bool = True
    clients: list[dict[str, Any]] | None = None


@app.get("/clients/roster")
def get_client_roster():
    """Return the pre-configured multi-client portfolio roster."""
    return {"clients": DEFAULT_CLIENT_ROSTER, "count": len(DEFAULT_CLIENT_ROSTER)}


@app.post("/run-all-clients")
def run_all_clients(req: RunAllClientsRequest):
    """Run full SEO/AEO/GEO audit, CRM merge, campaign pack, report, and optional video pack across all clients."""
    roster = req.clients if req.clients else DEFAULT_CLIENT_ROSTER
    results = []

    for item in roster:
        resolved = resolve_painpoints(
            PainPointRequest(
                client_name=item.get("client_name", ""),
                gmb_name=item.get("gmb_name", ""),
                target=item.get("target", ""),
                niche=item.get("niche", "General Business"),
                region=item.get("region", "India"),
                has_website=bool(item.get("has_website", bool(item.get("target", "").strip()))),
                rating=item.get("rating"),
                reviews_count=item.get("reviews_count"),
                recipient=item.get("recipient", "+918121921246"),
                channel=item.get("channel", "whatsapp"),
                auto_chain=True,
                credit_cost=5,
            )
        )

        video_report_url = None
        if req.include_video_packs:
            v_res = generate_video_pipeline(
                VideoPipelineRequest(
                    topic=item.get("video_topic") or f"Growth & Lead Automation for {item.get('client_name', 'Client')}",
                    niche=item.get("niche", "General Business"),
                    region=item.get("region", "India"),
                    platform="Instagram Reels / YouTube Shorts",
                    target_url=item.get("target", ""),
                    credit_cost=2,
                )
            )
            video_report_url = v_res["report_url"]

        audit = resolved.get("audit", {})
        results.append(
            {
                "client_name": resolved["crm_record"]["client_name"],
                "niche": resolved["crm_record"]["niche"],
                "region": resolved["crm_record"]["region"],
                "seo_score": audit.get("seo_score"),
                "aeo_score": audit.get("aeo_score"),
                "geo_score": audit.get("geo_score"),
                "crm_score": resolved["crm_record"]["score"],
                "stage": resolved["crm_record"]["stage"],
                "audit_report_url": resolved["report"]["url"],
                "video_report_url": video_report_url,
            }
        )

    return {
        "processed_count": len(results),
        "results": results,
        "credits_remaining": engine.credits_remaining,
    }



class SkillExecuteRequest(BaseModel):
    command: str = "/report"
    client_name: str = "Yuva Educational Institutions"
    target: str = "https://yuvaedu.org"
    niche: str = "Education & Admissions"
    region: str = "Hyderabad, Telangana, India"
    use_omniroute: bool = True
    credit_cost: int = Field(default=5, ge=0)


@app.post("/skills/execute")
def execute_marketing_skill(req: SkillExecuteRequest):
    """Execute slash-style marketing skills (/audit, /funnel, /copy, /email, /social, /seo, /report, /roi) with OmniRoute."""
    res = run_marketing_skill_command(
        command=req.command,
        client_name=req.client_name,
        target=req.target,
        niche=req.niche,
        region=req.region,
        use_omniroute=req.use_omniroute,
        omniroute_url=os.getenv("OMNIROUTE_BASE_URL", "http://127.0.0.1:20128/v1"),
        omniroute_api_key=os.getenv("OMNIROUTE_API_KEY", ""),
        mock_mode=engine.mock_mode,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    safe_cmd = req.command.strip().lstrip("/").lower() or "report"
    filename = f"skill-{safe_cmd}-{ts}.md"
    lines = [
        f"# Vriddhi Skill Execution ({res['command']}): {req.client_name}",
        f"- **Target:** {req.target or 'GMB / Local'} | **Niche:** {req.niche} | **Region:** {req.region}",
        f"- **OmniRoute Model:** {res['omniroute_enrichment'].get('model')} (active={res['omniroute_enrichment'].get('used_omniroute')})",
        "",
        "## 30-60-90 Day Execution Roadmap",
        "### Days 1-30 (Foundation)",
        *[f"- {x}" for x in res["ninety_day_plan"]["days_1_30_foundation"]],
        "### Days 31-60 (Acceleration)",
        *[f"- {x}" for x in res["ninety_day_plan"]["days_31_60_acceleration"]],
        "### Days 61-90 (Scale)",
        *[f"- {x}" for x in res["ninety_day_plan"]["days_61_90_scale"]],
        "",
        "## ROI & Conversion Impact Levers",
        f"- **Estimated Impact:** {res['roi_projection']['baseline_conversion_lift_est']}",
        *[f"- {x}" for x in res["roi_projection"]["key_levers"]],
    ]
    if res["omniroute_enrichment"].get("output"):
        lines.extend(["", "## OmniRoute AI Strategy Output", res["omniroute_enrichment"]["output"]])

    (REPORTS_DIR / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")

    agent = next(a for a in AGENTS_2050 if a["id"] == 1)
    try:
        job = engine.enqueue_job(
            agent=agent,
            payload=req.model_dump(),
            credit_cost=req.credit_cost,
            initial_result={
                "summary": f"Skill {res['command']} completed for {req.client_name} -> /reports/{filename}",
                "report_url": f"/reports/{filename}",
                "skill_result": res,
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": job.id,
        "report_url": f"/reports/{filename}",
        "skill_result": res,
        "credits_remaining": engine.credits_remaining,
    }



class WebsiteBuildRequest(BaseModel):
    client_name: str
    niche: str = "Healthcare / Clinic"
    region: str = "Hyderabad, Telangana, India"
    mode: str = "auto"  # auto | new_site | modify_existing
    existing_url: str = ""
    whatsapp_number: str = "+918121921246"
    primary_cta: str = "Book Free Consultation / Visit"
    offer_headline: str = ""
    primary_color: str = "#0f172a"
    accent_color: str = "#10b981"
    use_omniroute: bool = True
    credit_cost: int = Field(default=5, ge=0)


@app.post("/websites/build")
def build_client_website(req: WebsiteBuildRequest):
    """Build a new website (for GMB-only clients) or modernize an existing website URL and save previewable HTML."""
    result = build_or_modify_client_website(
        client_name=req.client_name,
        niche=req.niche,
        region=req.region,
        mode=req.mode,
        existing_url=req.existing_url,
        whatsapp_number=req.whatsapp_number,
        primary_cta=req.primary_cta,
        offer_headline=req.offer_headline,
        primary_color=req.primary_color,
        accent_color=req.accent_color,
        use_omniroute=req.use_omniroute,
        omniroute_url=os.getenv("OMNIROUTE_BASE_URL", "http://127.0.0.1:20128/v1"),
        omniroute_api_key=os.getenv("OMNIROUTE_API_KEY", ""),
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", req.client_name.lower()).strip("-") or "client-site"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    html_filename = f"site-{slug}-{ts}.html"
    (REPORTS_DIR / html_filename).write_text(result["html"], encoding="utf-8")

    agent = next(a for a in AGENTS_2050 if a["id"] == 4)
    try:
        job = engine.enqueue_job(
            agent=agent,
            payload=req.model_dump(),
            credit_cost=req.credit_cost,
            initial_result={
                "summary": f"Website ({result['mode']}) built for {req.client_name} -> /sites/{html_filename}",
                "preview_url": f"/sites/{html_filename}",
                "upgrades_applied": result["upgrades_applied"],
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": job.id,
        "mode": result["mode"],
        "client_name": req.client_name,
        "preview_url": f"/sites/{html_filename}",
        "local_file_path": str(REPORTS_DIR / html_filename),
        "upgrades_applied": result["upgrades_applied"],
        "credits_remaining": engine.credits_remaining,
    }


@app.get("/sites/{filename}", response_class=HTMLResponse)
def serve_generated_site(filename: str):
    """Serve a generated or modernized client HTML5 website preview."""
    safe_name = Path(filename).name
    filepath = REPORTS_DIR / safe_name
    if not filepath.exists() or not filepath.is_file():
        raise HTTPException(status_code=404, detail="Generated site not found")
    return filepath.read_text(encoding="utf-8", errors="ignore")



@app.get("/templates/catalog")
def get_component_catalog(component_type: str = ""):
    """List modular Vriddhi skills, agents, commands, hooks, MCP bridges, and loops."""
    items = VRIDDHI_COMPONENT_CATALOG
    if component_type.strip():
        t_clean = component_type.strip().lower()
        items = [c for c in items if c["type"].lower() == t_clean]
    return {"components": items, "count": len(items)}


@app.get("/jobs")
def list_jobs():
    return {
        "jobs": [
            {
                "id": j.id,
                "agent_id": j.agent_id,
                "agent_name": j.agent_name,
                "credit_cost": j.credit_cost,
                "safe_mode": j.safe_mode,
                "mock_mode": j.mock_mode,
                "payload": j.payload,
                "status": j.status.value,
                "result": j.result,
                "error": j.error,
                "created_at": j.created_at,
            }
            for j in engine.jobs
        ],
        "audit_events": engine.audit_events,
        "credits_remaining": engine.credits_remaining,
        "crm_clients": CRM_CLIENTS,
    }
class GmbLeadItem(BaseModel):
    client_name: str
    niche: str = "Clinic / Real Estate / Local Business"
    region: str = "Hyderabad, Telangana, India"
    whatsapp_number: str = "+918121921246"
    primary_cta: str = "Book Free Consultation / Site Visit"
    offer_headline: str = ""
    primary_color: str = "#0f172a"
    accent_color: str = "#10b981"


class BatchGmbWebsiteRequest(BaseModel):
    leads: list[GmbLeadItem]
    use_omniroute: bool = True
    credit_cost_per_site: int = Field(default=2, ge=0)


@app.post("/websites/batch-gmb")
def batch_build_gmb_websites(req: BatchGmbWebsiteRequest):
    import json as _json
    import json as _json
    """Batch-generate previewable websites for GMB leads without websites and log preview URLs."""
    import csv

    reports_dir = Path(os.getenv("VRIDDHI_REPORTS_DIR", "reports"))
    reports_dir.mkdir(parents=True, exist_ok=True)
    log_records: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")

    for lead in req.leads:
        try:
            built = build_or_modify_client_website(
                client_name=lead.client_name,
                niche=lead.niche,
                region=lead.region,
                mode="new_site",
                existing_url="",
                whatsapp_number=lead.whatsapp_number,
                primary_cta=lead.primary_cta,
                offer_headline=lead.offer_headline,
                primary_color=lead.primary_color,
                accent_color=lead.accent_color,
                use_omniroute=req.use_omniroute,
                omniroute_url=os.getenv("OMNIROUTE_BASE_URL", "http://127.0.0.1:20128/v1"),
                omniroute_api_key=os.getenv("OMNIROUTE_API_KEY", ""),
            )
            html_content = built.get("html", "") if isinstance(built, dict) else str(built)
            slug = re.sub(r"[^a-z0-9]+", "-", lead.client_name.lower()).strip("-") or "gmb-lead"
            filename = f"site-{slug}-{ts}.html"
            out_path = reports_dir / filename
            out_path.write_text(html_content, encoding="utf-8")

            preview_url = f"/sites/{filename}"
            full_preview_url = f"http://127.0.0.1:8097{preview_url}"
            log_records.append(
                {
                    "client_name": lead.client_name,
                    "niche": lead.niche,
                    "region": lead.region,
                    "whatsapp_number": lead.whatsapp_number,
                    "preview_url": preview_url,
                    "full_preview_url": full_preview_url,
                    "local_file_path": str(out_path.resolve()),
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        except Exception as exc:
            errors.append({"client_name": lead.client_name, "error": str(exc)})

    csv_path = reports_dir / "gmb_preview_urls.csv"
    json_path = reports_dir / "gmb_preview_urls.json"
    json_path.write_text(_json.dumps(log_records, indent=2, ensure_ascii=False), encoding="utf-8")

    fieldnames = [
        "client_name",
        "niche",
        "region",
        "whatsapp_number",
        "preview_url",
        "full_preview_url",
        "local_file_path",
        "generated_at",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(log_records)

    return {
        "generated_count": len(log_records),
        "errors_count": len(errors),
        "errors": errors,
        "csv_log_path": str(csv_path.resolve()),
        "json_log_path": str(json_path.resolve()),
        "results": log_records,
    }
class SafeDispatchRequest(BaseModel):
    public_base_url: str = ""
    approve_live: bool = False
    use_lead_phone: bool = False
    test_phone: str = "918121921246"


@app.post("/websites/dispatch-safe")
def validate_and_stage_gmb_dispatch(req: SafeDispatchRequest):
    """Run pre_dispatch_guard on reports/gmb_preview_urls.csv and stage or validate outreach."""
    import csv as _csv
    import sys as _sys
    from pathlib import Path as _Path

    hooks_dir = _Path(__file__).resolve().parents[3] / ".claude" / "hooks"
    if str(hooks_dir) not in _sys.path:
        _sys.path.insert(0, str(hooks_dir))
    from pre_dispatch_guard import validate_dispatch_batch

    csv_path = _Path("reports/gmb_preview_urls.csv")
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="reports/gmb_preview_urls.csv not found")

    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(_csv.DictReader(f))

    base = req.public_base_url.strip().rstrip("/")
    records = []
    for row in rows:
        rel = (row.get("preview_url") or "").lstrip("/")
        resolved_url = f"{base}/{rel}" if base else (row.get("full_preview_url") or "")
        recipient = row.get("whatsapp_number", req.test_phone) if req.use_lead_phone else req.test_phone
        records.append({
            "client_name": row.get("client_name", ""),
            "niche": row.get("niche", ""),
            "region": row.get("region", ""),
            "preview_url": resolved_url,
            "recipient_phone": recipient,
            "message": f"Hi {row.get('client_name', 'Team')}, preview your new website here: {resolved_url}",
        })

    guard = validate_dispatch_batch(
        records,
        approve_live=req.approve_live,
        use_lead_phone=req.use_lead_phone,
        public_base_url=base,
    )
    if not guard["allowed"]:
        raise HTTPException(status_code=403, detail=guard)

    return {"guard": guard, "staged_count": len(records), "records": records}
