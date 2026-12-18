import json
import os
import sys
import urllib.request

WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)

def trigger_stage(stage: str, payload: dict) -> int:
    body = json.dumps({"stage": stage, **payload}).encode("utf-8")
    req = urllib.request.Request(
        WEBHOOK_URL,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "outreach_safe_mode"
    sample = {
        "lead_id": "VRIDDHI-001",
        "client_name": "Vriddhi Test Clinic Hyderabad",
        "niche": "Healthcare Clinic | GAP_FUNNEL_AUTOMATION",
        "region": "Hyderabad",
        "recipient_phone": "918121921246",
        "preview_url": "https://bandlachary-del.github.io/vriddhi-2050/",
        "outreach_message": "Your local growth preview and audit scorecard are ready.",
        "report_summary": "Monthly KPI & ROI report ready for review.",
        "invoice_status": "DRAFT_SAFE_MODE",
        "approved": False,
        "safe_mode": True,
    }
    status = trigger_stage(stage, sample)
    print(f"Stage={stage} | Webhook HTTP Status={status}")
