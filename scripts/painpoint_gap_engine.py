import json
import os
import ssl
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from seo_aeo_geo_auditor import audit_website

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
QUEUE_LOG = BASE_DIR / "data" / "jarvis_24x7_events.jsonl"
WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)


def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def analyze_lead_pain_points(lead: dict) -> dict:
    """
    Evaluates a lead from GMB, LinkedIn, Practo, TS RERA, or regional directories
    and detects gaps across: Website, GMB/Reviews, WhatsApp Automation, LinkedIn/B2B,
    and SEO + AEO + GEO.
    """
    name = lead.get("client_name", "Unknown Business")
    source = lead.get("source", "GMB")  # GMB | LinkedIn | Practo | TS_RERA | Directory
    country = lead.get("country", "India")
    website = lead.get("website", "").strip()
    has_gmb = bool(lead.get("has_gmb", source in ("GMB", "Practo")))
    rating = float(lead.get("rating", 0.0) or 0.0)
    reviews = int(lead.get("reviews", 0) or 0)
    has_whatsapp_auto = bool(lead.get("has_whatsapp_auto", False))
    has_linkedin_presence = bool(lead.get("has_linkedin_presence", source == "LinkedIn"))

    audit = audit_website(website) if website else {
        "url": "",
        "reachable": False,
        "seo_score": 0,
        "aeo_score": 0,
        "geo_score": 0,
        "overall_score": 0,
        "findings": ["No website URL present; missing web funnel, schema, and search/AI visibility."],
    }

    pain_points = []
    priority_actions = []

    # Gap 1: Website vs. GMB / Ratings / Reviews / WhatsApp Automation
    if audit.get("reachable") and (not has_gmb or rating < 4.2 or reviews < 25):
        pain_points.append(
            f"Has website ({audit['url']}), but weak/missing local listing or review proof (GMB={has_gmb}, rating={rating}, reviews={reviews})."
        )
        priority_actions.append("Deploy GMB profile optimization + automated review & local map ranking workflow.")

    if not audit.get("reachable") and (has_gmb or has_linkedin_presence or reviews >= 10):
        pain_points.append(
            f"Has active {source} / profile / reviews ({reviews}), but lacks a fast conversion website & landing funnel."
        )
        priority_actions.append("Build conversion-focused landing site + instant lead capture funnel.")

    if not has_whatsapp_auto:
        pain_points.append("No automated WhatsApp lead capture, instant reply, or follow-up/recall sequence detected.")
        priority_actions.append("Connect WhatsApp / Evolution API workflow for instant lead response & follow-ups.")

    if source.lower() == "linkedin" and not has_linkedin_presence:
        pain_points.append("LinkedIn / B2B authority and outbound DM/lead-magnet funnel under-utilized.")
        priority_actions.append("Set up LinkedIn ICP lead capture + multi-touch outreach & booking flow.")

    # Gap 2: SEO + AEO + GEO standards
    if audit.get("seo_score", 0) < 70:
        pain_points.append(f"Technical/On-Page SEO below target ({audit.get('seo_score', 0)}/100).")
        priority_actions.append("Fix title/meta, single H1, internal links, mobile speed, and indexation.")

    if audit.get("aeo_score", 0) < 70:
        pain_points.append(f"Answer Engine Optimization (AEO) low ({audit.get('aeo_score', 0)}/100) — missing question headings & direct answers.")
        priority_actions.append("Add question-led headings, 40-60 word direct answer blocks, and FAQ sections.")

    if audit.get("geo_score", 0) < 70:
        pain_points.append(f"Generative Engine Optimization (GEO) low ({audit.get('geo_score', 0)}/100) — missing JSON-LD schema & verifiable entity data.")
        priority_actions.append("Inject JSON-LD schema (LocalBusiness/Organization/FAQPage), entity facts & proof stats.")

    invoice_no = f"INV-{datetime.now().strftime('%Y%m')}-{abs(hash(name + country)) % 9000 + 1000}"
    report_slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    report_path = REPORTS_DIR / f"{report_slug}_jarvis.md"

    report_md = f"""# Vriddhi Jarvis Client Intelligence & Execution Plan — {name}
- **Timestamp:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}
- **Source & Market:** {source} | {country}
- **Website:** {audit.get('url') or 'None'}
- **Scores:** SEO {audit.get('seo_score', 0)}/100 | AEO {audit.get('aeo_score', 0)}/100 | GEO {audit.get('geo_score', 0)}/100 | Overall {audit.get('overall_score', 0)}/100
- **Draft Invoice Ref:** {invoice_no}

## Detected Pain Points
{chr(10).join(f"- {p}" for p in pain_points) if pain_points else "- Baseline healthy; focus on scaling campaigns and conversion rate."}

## Prioritized Automation & Fixes
{chr(10).join(f"- {a}" for a in priority_actions) if priority_actions else "- Maintain weekly SEO/AEO/GEO monitoring and monthly ROI reporting."}

## Project Delivery, Monthly Report & Invoicing Loop
1. **Delivery:** Deploy website/funnel fixes, JSON-LD schema, FAQ/AEO blocks, and WhatsApp/CRM automation.
2. **Monthly Report:** Automated monthly summary of leads captured, response speed, search/AI visibility, and pipeline ROI.
3. **Invoicing:** Issue {invoice_no} tied to milestone delivery / monthly retainer.
"""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_md, encoding="utf-8")

    return {
        "client_name": name,
        "source": source,
        "country": country,
        "audit": audit,
        "pain_points": pain_points,
        "priority_actions": priority_actions,
        "invoice_ref": invoice_no,
        "report_path": str(report_path),
    }


def dispatch_safe_mode(result: dict, phone: str = "918121921246") -> str:
    payload = {
        "stage": "jarvis_24x7_pipeline",
        "lead_id": f"JRV-{abs(hash(result['client_name'] + result['invoice_ref'])) % 9000 + 1000}",
        "client_name": result["client_name"],
        "niche": f"{result['source']} ({result['country']}) | SEO:{result['audit'].get('seo_score', 0)} AEO:{result['audit'].get('aeo_score', 0)} GEO:{result['audit'].get('geo_score', 0)}",
        "region": result["country"],
        "recipient_phone": phone,
        "website": result["audit"].get("url", ""),
        "pain_points": " | ".join(result["pain_points"][:3]),
        "invoice_ref": result["invoice_ref"],
        "report_path": result["report_path"],
        "safe_mode": True,
        "approved": False,
    }
    QUEUE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with QUEUE_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "payload": payload}) + "\n")

    try:
        req = urllib.request.Request(
            WEBHOOK_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "Vriddhi-Automation/1.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12, context=_ssl_ctx()) as resp:
            return f"HTTP_{resp.status}"
    except Exception as exc:
        return f"QUEUED_LOCAL_ONLY ({exc})"


if __name__ == "__main__":
    sample_leads = [
        {
            "client_name": "Yuva Educational Institutions",
            "source": "GMB",
            "country": "India",
            "website": "https://yuvaedu.org",
            "has_gmb": True,
            "rating": 4.5,
            "reviews": 40,
            "has_whatsapp_auto": False,
            "has_linkedin_presence": True,
        },
        {
            "client_name": "Dubai Marina Realty Advisory",
            "source": "LinkedIn",
            "country": "UAE",
            "website": "https://example.com",
            "has_gmb": False,
            "rating": 0.0,
            "reviews": 0,
            "has_whatsapp_auto": False,
            "has_linkedin_presence": True,
        },
    ]
    for item in sample_leads:
        res = analyze_lead_pain_points(item)
        status = dispatch_safe_mode(res)
        print(json.dumps({
            "client": res["client_name"],
            "scores": {
                "seo": res["audit"].get("seo_score"),
                "aeo": res["audit"].get("aeo_score"),
                "geo": res["audit"].get("geo_score"),
            },
            "pain_points": res["pain_points"],
            "invoice_ref": res["invoice_ref"],
            "report_path": res["report_path"],
            "webhook": status,
        }, indent=2))
