import json
import os
import sqlite3
import urllib.request
import ssl
def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()

from datetime import datetime, timezone
from pathlib import Path
from seo_aeo_geo_auditor import audit_website

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "vriddhi_platform.db"
REPORTS_DIR = BASE_DIR / "reports"
WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)

PAIN_POINT_PLAYBOOKS = {
    "education": {
        "pains": [
            "Admission enquiry drop-off outside office hours across hostels/campuses",
            "Parents comparing fee structures, coaching tracks (MPC/BiPC/NEET/EAPCET/NDA), and safety before visiting",
            "Manual follow-up delays on campus tour & prospectus requests",
        ],
        "agents": ["Admission Funnel Agent", "SEO/AEO/GEO Campus Auditor", "WhatsApp Follow-Up Agent", "Onboarding & Reporting Agent"],
        "deliverables": ["Admissions Landing & Enquiry Flow", "FAQ/Course Schema + Answer Blocks", "Automated WhatsApp/Email Follow-Up", "Monthly Lead & Admission ROI Report + Invoice"],
    },
    "healthcare": {
        "pains": [
            "Missed clinic calls and unbooked appointment slots during peak OPD/consultation hours",
            "Low local review velocity and missing MedicalClinic/LocalBusiness schema on Google & AI search",
            "No automated patient recall or treatment follow-up reminders",
        ],
        "agents": ["Clinic Booking & Recall Agent", "Local SEO/AEO/GEO Auditor", "Review & Reputation Agent", "Monthly Clinic Growth & Billing Agent"],
        "deliverables": ["Instant Appointment & Callback Funnel", "LocalBusiness/Clinic Schema + Service Pages", "Automated Patient Recall Sequence", "Monthly Patient ROI Report + GST Invoice"],
    },
    "real_estate": {
        "pains": [
            "Slow response to property/project/RERA enquiries leading to lost buyer/investor intent",
            "Unqualified leads wasting sales team time on site visits",
            "Missing structured project/location answers for buyers searching on Google and AI assistants",
        ],
        "agents": ["Lead Triage & Qualification Agent", "Project SEO/AEO/GEO Auditor", "Site-Visit Booking Agent", "Client Reporting & Billing Agent"],
        "deliverables": ["Property/Project Capture & Routing Funnel", "Location & FAQ Schema + Answer Blocks", "Automated Viewing & Follow-Up Cadence", "Monthly Pipeline Report + Client Invoice"],
    },
    "default": {
        "pains": [
            "Fragmented lead capture and slow first-response times across web, WhatsApp, and search",
            "Low visibility in search rankings, answer boxes, and AI-generated recommendations",
            "Manual client reporting, deliverable handoffs, and invoice tracking",
        ],
        "agents": ["Jarvis Orchestrator", "SEO/AEO/GEO Auditor", "Outreach & CRM Agent", "Delivery, Report & Invoice Agent"],
        "deliverables": ["Conversion Funnel & Lead Capture", "SEO + AEO + GEO Optimization Pack", "CRM & Automated Follow-Up", "Monthly Performance Report + Invoice"],
    },
}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS client_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            client_name TEXT,
            website TEXT,
            vertical TEXT,
            phone TEXT,
            seo_score INTEGER,
            aeo_score INTEGER,
            geo_score INTEGER,
            overall_score INTEGER,
            webhook_status TEXT,
            report_path TEXT,
            payload_json TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def detect_vertical(vertical_input: str, client_name: str) -> str:
    text = f"{vertical_input} {client_name}".lower()
    if any(k in text for k in ("edu", "school", "college", "academy", "admission", "yuva")):
        return "education"
    if any(k in text for k in ("health", "clinic", "dental", "aesthetic", "hospital", "medical", "radiant")):
        return "healthcare"
    if any(k in text for k in ("real estate", "property", "rera", "realty", "housing")):
        return "real_estate"
    return "default"


def jarvis_plan_dag(goal: str, client_name: str, vertical: str) -> dict:
    vkey = detect_vertical(vertical, client_name)
    pb = PAIN_POINT_PLAYBOOKS[vkey]
    return {
        "orchestrator": "JARVIS + ASTRA",
        "goal": goal or f"End-to-end growth, SEO/AEO/GEO audit, delivery, reporting & invoicing for {client_name}",
        "client_name": client_name,
        "vertical": vkey,
        "pain_points": pb["pains"],
        "dag_steps": [
            {"step": 1, "stage": "Diagnose & Audit", "detail": "Run SEO + AEO + GEO audit and map vertical pain points."},
            {"step": 2, "stage": "Build & Fix", "detail": "Generate technical fixes, answer blocks, schema, and landing/funnel assets."},
            {"step": 3, "stage": "Outreach & Qualify", "detail": "Queue safe-mode or approved outreach and route high-intent replies."},
            {"step": 4, "stage": "Deliver Project", "detail": "Execute onboarding checklist and publish client deliverables."},
            {"step": 5, "stage": "Report & Invoice", "detail": "Generate monthly KPI report and client invoice record."},
        ],
        "recommended_agents": pb["agents"],
        "deliverables": pb["deliverables"],
    }


def run_full_client_automation(client_name: str, website: str, vertical: str, phone: str, goal: str = "", send_webhook: bool = True) -> dict:
    init_db()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    vkey = detect_vertical(vertical, client_name)
    pb = PAIN_POINT_PLAYBOOKS[vkey]
    audit = audit_website(website)
    dag = jarvis_plan_dag(goal, client_name, vertical)

    safe_slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in f"{client_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    report_file = REPORTS_DIR / f"{safe_slug}.md"

    invoice_ref = f"INV-{datetime.now().strftime('%Y%m')}-{abs(hash(client_name)) % 9000 + 1000}"
    md_content = f"""# Vriddhi Client Automation Report — {client_name}
- **Generated:** {now}
- **Website:** {audit['url']}
- **Vertical:** {vkey}
- **Contact / Safe-Mode Phone:** {phone}
- **Invoice Reference:** {invoice_ref} (Draft / Safe-Mode)

## 1. SEO + AEO + GEO Audit Scores
- **SEO Score:** {audit['seo_score']}/100
- **AEO Score:** {audit['aeo_score']}/100
- **GEO Score:** {audit['geo_score']}/100
- **Overall Search & AI Readiness:** {audit['overall_score']}/100

## 2. Key Audit Findings
{chr(10).join(f"- {item}" for item in audit['findings'])}

## 3. Client Pain Points & Assigned Agents
**Pain Points:**
{chr(10).join(f"- {p}" for p in pb['pains'])}

**Assigned Agents & Skills:**
{chr(10).join(f"- {a}" for a in pb['agents'])}

## 4. Delivery, Monthly Reporting & Invoicing Package
- **Deliverables:** {", ".join(pb['deliverables'])}
- **Monthly Report Cadence:** Automated KPI & lead/enquiry/booking summary on the 1st of every month.
- **Billing & Invoice:** {invoice_ref} generated with itemised growth, SEO/AEO/GEO, and automation scope.
"""
    report_file.write_text(md_content, encoding="utf-8")

    webhook_payload = {
        "stage": "full_client_automation",
        "lead_id": f"VRD-{abs(hash(client_name + website)) % 9000 + 1000}",
        "client_name": client_name,
        "website": audit["url"],
        "niche": f"{vertical or vkey} | SEO:{audit['seo_score']} AEO:{audit['aeo_score']} GEO:{audit['geo_score']}",
        "region": "Hyderabad / Global",
        "recipient_phone": phone,
        "seo_score": audit["seo_score"],
        "aeo_score": audit["aeo_score"],
        "geo_score": audit["geo_score"],
        "overall_score": audit["overall_score"],
        "invoice_ref": invoice_ref,
        "report_file": str(report_file),
        "safe_mode": True,
        "approved": False,
    }

    webhook_status = "SKIPPED"
    if send_webhook and WEBHOOK_URL:
        try:
            req = urllib.request.Request(
                WEBHOOK_URL,
                data=json.dumps(webhook_payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "Vriddhi-Automation/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12, context=_ssl_ctx()) as resp:
                webhook_status = f"HTTP_{resp.status}"
        except Exception as exc:
            webhook_status = f"ERROR: {exc}"

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO client_runs (
            created_at, client_name, website, vertical, phone,
            seo_score, aeo_score, geo_score, overall_score,
            webhook_status, report_path, payload_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            now,
            client_name,
            audit["url"],
            vkey,
            phone,
            audit["seo_score"],
            audit["aeo_score"],
            audit["geo_score"],
            audit["overall_score"],
            webhook_status,
            str(report_file),
            json.dumps(webhook_payload),
        ),
    )
    conn.commit()
    conn.close()

    return {
        "audit": audit,
        "jarvis_dag": dag,
        "invoice_ref": invoice_ref,
        "report_path": str(report_file),
        "webhook_status": webhook_status,
    }


if __name__ == "__main__":
    import sys
    cname = sys.argv[1] if len(sys.argv) > 1 else "Yuva Educational Institutions"
    site = sys.argv[2] if len(sys.argv) > 2 else "https://yuvaedu.org"
    vert = sys.argv[3] if len(sys.argv) > 3 else "Education & Admissions"
    ph = sys.argv[4] if len(sys.argv) > 4 else "918121921246"
    res = run_full_client_automation(cname, site, vert, ph, goal="Run SEO+AEO+GEO audit, DAG plan, report & invoice")
    print(json.dumps(res, indent=2))
