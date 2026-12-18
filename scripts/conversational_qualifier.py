import json
import os
import ssl
import urllib.request
from pathlib import Path

WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)
SAFE_MODE = os.getenv("SAFE_MODE", "true").lower() != "false"
SANDBOX_PHONE = os.getenv("VRIDDHI_SANDBOX_PHONE", "918121921246")


def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def build_helpful_qualification_flow(lead: dict) -> dict:
    name = lead.get("client_name", "your team")
    vertical = lead.get("vertical", "Business Growth")
    region = lead.get("region", "Hyderabad")
    website = lead.get("website", "")

    if "health" in vertical.lower() or "dental" in vertical.lower() or "clinic" in vertical.lower():
        opening = (
            f"Hi {name} team — we checked local search & AI visibility for {region} and noted opportunities "
            f"to turn more patient searches/calls into confirmed appointments and recall visits. "
            f"Would you like a 1-page summary of the top 3 quick wins?"
        )
        questions = [
            "1. What is your #1 priority right now: new appointment bookings, missed-call/WhatsApp follow-up, or patient recall/reviews?",
            "2. Roughly how many daily/weekly patient enquiries come in across calls, WhatsApp, and your website?",
            "3. Who handles front-desk/appointment scheduling so we can share the exact workflow?",
        ]
    elif "edu" in vertical.lower() or "school" in vertical.lower() or "college" in vertical.lower():
        opening = (
            f"Hello {name} team — we reviewed admission search & answer readiness for {region} "
            f"where parents compare courses, hostels/campuses, and fees. "
            f"Want us to send over a concise admission-funnel & response-speed checklist?"
        )
        questions = [
            "1. Which admission/course tracks or campuses are your main focus this cycle?",
            "2. How quickly are parent WhatsApp, call, and web enquiries getting a first response today?",
            "3. Would you like a quick walkthrough of automated follow-ups and campus-visit reminders?",
        ]
    else:
        opening = (
            f"Hi {name} — we reviewed {website or 'your current web presence'} for search and AI-answer visibility "
            f"and mapped where high-intent leads can be captured and followed up faster. "
            f"Open to seeing the short gap breakdown?"
        )
        questions = [
            "1. What is your primary growth goal this month: more qualified leads, faster follow-up, or better conversion?",
            "2. Which channel brings your best leads right now (Search/GMB, LinkedIn, Ads, or Referrals)?",
            "3. Who is the best person to review a 1-page audit & automation plan?",
        ]

    return {
        "client_name": name,
        "vertical": vertical,
        "region": region,
        "website": website,
        "mode": "SAFE_MODE_SANDBOX" if SAFE_MODE else "LIVE",
        "target_phone": SANDBOX_PHONE if SAFE_MODE else lead.get("phone", SANDBOX_PHONE),
        "opening_message_under_40_words": opening,
        "progressive_questions": questions,
        "human_handoff_rule": "Escalate immediately to human specialist when user asks for pricing/custom scope, expresses frustration, or requests direct call.",
    }


def dispatch_qualified_preview(lead: dict) -> dict:
    flow = build_helpful_qualification_flow(lead)
    payload = {
        "stage": "conversational_qualification_safe_mode",
        "client_name": flow["client_name"],
        "vertical": flow["vertical"],
        "region": flow["region"],
        "website": flow["website"],
        "recipient_phone": flow["target_phone"],
        "outreach_message": flow["opening_message_under_40_words"],
        "safe_mode": SAFE_MODE,
        "approved": False,
    }
    status = "SKIPPED"
    if WEBHOOK_URL:
        try:
            req = urllib.request.Request(
                WEBHOOK_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "Vriddhi-Qualifier/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12, context=_ssl_ctx()) as resp:
                status = f"HTTP_{resp.status}"
        except Exception as exc:
            status = f"ERROR: {exc}"
    return {"flow": flow, "webhook_status": status}


if __name__ == "__main__":
    sample_leads = [
        {
            "client_name": "The Dental Specialists Banjara Hills",
            "vertical": "Healthcare & Aesthetics",
            "region": "Banjara Hills, Hyderabad",
            "website": "https://www.thedentalspecialists.in/department-of-pedodonitics",
            "phone": "918121921246",
        },
        {
            "client_name": "Yuva Educational Institutions",
            "vertical": "Education & EdTech",
            "region": "Hyderabad, Telangana",
            "website": "https://yuvaedu.org",
            "phone": "918121921246",
        },
    ]
    for item in sample_leads:
        print(json.dumps(dispatch_qualified_preview(item), indent=2))
