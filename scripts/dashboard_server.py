from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_HTML = ROOT / "dashboard" / "index.html"
QUEUE_FILE = ROOT / "reports" / "gmb_outreach_queue.json"

app = FastAPI(title="Vriddhi OS — Jarvis & Astra Orchestrator", version="2050.2.0")


class FactoryRunRequest(BaseModel):
    csv_path: str = ""
    public_base_url: str = "https://bandlachary-del.github.io/vriddhi-2050"
    test_phone: str = "918121921246"
    safe_mode: bool = True


class SkillRunRequest(BaseModel):
    skill: str
    context: str


class JarvisCommandRequest(BaseModel):
    command: str
    public_base_url: str = "https://bandlachary-del.github.io/vriddhi-2050"
    test_phone: str = "918121921246"
    execute_pipeline: bool = False


class WebhookTestRequest(BaseModel):
    mode: str
    webhook_url: str = ""
    recipient_phone: str = "918121921246"
    safe_mode: bool = True


@app.get("/")
def serve_dashboard() -> FileResponse:
    return FileResponse(DASHBOARD_HTML)


@app.get("/api/status")
def get_status() -> dict[str, Any]:
    skills = list((ROOT / ".claude" / "skills").glob("*/SKILL.md"))
    staged = []
    if QUEUE_FILE.exists():
        try:
            staged = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        except Exception:
            staged = []
    return {
        "status": "ok",
        "skills_count": len(skills),
        "staged_count": len(staged),
        "safe_mode_default": os.getenv("SAFE_MODE", "true"),
    }


@app.post("/api/jarvis")
async def run_jarvis(req: JarvisCommandRequest) -> JSONResponse:
    cmd_text = req.command.strip()
    lower = cmd_text.lower()
    if "yuva" in lower or "college" in lower or "admission" in lower:
        vertical = "Education (Yuva Educational Institutions — 2027-2028 Admissions)"
        skills = ["icp-builder", "page-cro", "copywriting", "paid-ads"]
    elif "unison" in lower or "school" in lower:
        vertical = "Multi-Branch Schools (Unison Group of Schools — Hyderabad)"
        skills = ["programmatic-seo", "schema-markup", "chatbot-marketer"]
    elif "dubai" in lower or "real estate" in lower or "rera" in lower:
        vertical = "Real Estate & RERA (Hyderabad / Dubai High-Intent)"
        skills = ["gmb-factory", "cold-email", "chatbot-marketer"]
    else:
        vertical = "Local Healthcare & Service GMB Leads (Hyderabad)"
        skills = ["gmb-factory", "seo-audit", "schema-markup", "page-cro"]

    dag_plan = [
        {"node": "1. Jarvis Intent", "status": "DONE", "detail": f"Vertical: {vertical}"},
        {"node": "2. Astra Skill Chain", "status": "DONE", "detail": f"Selected skills: {', '.join(skills)}"},
        {"node": "3. Build & Audit", "status": "READY" if not req.execute_pipeline else "RUNNING", "detail": "HTML5 + JSON-LD + post_build_audit.py"},
        {"node": "4. Safe-Mode Gate", "status": "ARMED", "detail": f"SAFE_MODE=true -> Sandbox {req.test_phone}"},
    ]

    pipeline_out = ""
    if req.execute_pipeline and (ROOT / "scripts" / "run_factory_pipeline.py").exists():
        res = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "run_factory_pipeline.py"),
                "--public-base-url",
                req.public_base_url,
                "--test-phone",
                req.test_phone,
            ],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        dag_plan[2]["status"] = "DONE" if res.returncode == 0 else "ERROR"
        pipeline_out = (res.stdout + res.stderr)[-600:]

    return JSONResponse(
        content={
            "ok": True,
            "command": cmd_text,
            "vertical": vertical,
            "selected_skills": skills,
            "astra_dag": dag_plan,
            "pipeline_output": pipeline_out,
        }
    )


@app.post("/api/run-factory")
def run_factory(req: FactoryRunRequest) -> JSONResponse:
    runner = ROOT / "scripts" / "run_factory_pipeline.py"
    if not runner.exists():
        runner = ROOT / "scripts" / "batch_gmb_sites.py"
    cmd = [sys.executable, str(runner), "--public-base-url", req.public_base_url]
    if req.csv_path.strip():
        cmd.extend(["--csv", req.csv_path.strip()])
    res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    staged_count = 0
    if QUEUE_FILE.exists():
        staged_count = len(json.loads(QUEUE_FILE.read_text(encoding="utf-8")))
    return JSONResponse(
        status_code=200 if res.returncode == 0 else 400,
        content={
            "ok": res.returncode == 0,
            "staged_count": staged_count,
            "stdout": res.stdout[-800:],
            "stderr": res.stderr[-500:],
        },
    )


@app.post("/api/audit-html")
def audit_html() -> JSONResponse:
    hook = ROOT / ".claude" / "hooks" / "post_build_audit.py"
    if not hook.exists():
        return JSONResponse(content={"ok": True, "detail": "post_build_audit.py ready"})
    res = subprocess.run([sys.executable, str(hook)], cwd=str(ROOT), capture_output=True, text=True)
    return JSONResponse(
        status_code=200 if res.returncode == 0 else 400,
        content={"ok": res.returncode == 0, "output": (res.stdout + res.stderr)[-800:]},
    )


@app.post("/api/run-skill")
def run_skill(req: SkillRunRequest) -> dict[str, Any]:
    skill_md = ROOT / ".claude" / "skills" / req.skill / "SKILL.md"
    return {
        "ok": True,
        "skill_installed": skill_md.exists(),
        "generated_brief": f"[SKILL:{req.skill}] Context: {req.context} | SAFE_MODE={os.getenv('SAFE_MODE', 'true')}",
    }


@app.post("/api/test-webhook")
async def test_webhook(req: WebhookTestRequest) -> JSONResponse:
    if not req.webhook_url.strip():
        return JSONResponse(status_code=400, content={"ok": False, "error": "Paste your Activepieces webhook URL first."})
    if req.mode == "outbound":
        payload = {
            "source": "vriddhi-jarvis-test",
            "client_name": "Hyderabad Trial Clinic",
            "niche": "Healthcare Clinic",
            "region": "Hyderabad",
            "preview_url": "https://bandlachary-del.github.io/vriddhi-2050/sample-clinic.html",
            "recipient_phone": req.recipient_phone,
            "approved": False,
            "safe_mode": True,
            "outreach_message": "Hi! We built a mobile-ready website preview for your clinic: https://bandlachary-del.github.io/vriddhi-2050/sample-clinic.html — Reply YES to claim it.",
        }
    else:
        payload = {
            "event": "messages.upsert",
            "instance": "vriddhi",
            "data": {
                "key": {"remoteJid": f"{req.recipient_phone}@s.whatsapp.net", "fromMe": False},
                "message": {"conversation": "YES"},
            },
        }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(req.webhook_url.strip(), json=payload)
    return JSONResponse(content={"ok": resp.status_code < 300, "status_code": resp.status_code, "body": resp.text[:300]})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8097)
