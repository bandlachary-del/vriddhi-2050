import json
import os
import ssl
import urllib.request
from painpoint_gap_engine import analyze_lead_pain_points, dispatch_safe_mode
from quality_report_and_invoice import generate_quality_report_and_invoice

OMNIROUTE_BASE = os.getenv("OMNIROUTE_BASE_URL", "http://localhost:20128/v1")


def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def check_omniroute() -> dict:
    try:
        headers = {"User-Agent": "Vriddhi-2050/1.0"}
        api_key = os.getenv("OMNIROUTE_API_KEY", "").strip()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(f"{OMNIROUTE_BASE}/models", headers=headers)
        with urllib.request.urlopen(req, timeout=4, context=_ssl_ctx()) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
            return {"online": True, "base_url": OMNIROUTE_BASE, "models_count": len(models), "models": models[:8]}
    except Exception as exc:
        return {"online": False, "base_url": OMNIROUTE_BASE, "error": str(exc)}


def run_vriddhi_2050_suite(lead: dict, currency: str = "INR", setup_fee: int = 15000, retainer: int = 25000) -> dict:
    omni = check_omniroute()
    pain_res = analyze_lead_pain_points(lead)
    wh_status = dispatch_safe_mode(pain_res, phone=lead.get("phone", os.getenv("VRIDDHI_SANDBOX_PHONE", "918121921246")))
    pkg = generate_quality_report_and_invoice(
        client_name=lead["client_name"],
        website=lead.get("website", ""),
        vertical=lead.get("vertical", lead.get("source", "Digital Growth")),
        market=lead.get("country", "India"),
        currency=currency,
        retainer_amount=retainer,
        setup_fee=setup_fee,
    )
    return {
        "platform": "VRIDDHI 2050 Autonomous Multi-Agent Growth Engine",
        "omniroute": omni,
        "client": lead["client_name"],
        "scores": pkg["scores"],
        "pain_points": pain_res["pain_points"],
        "priority_actions": pain_res["priority_actions"],
        "quality_report": pkg["quality_report_path"],
        "invoice_id": pkg["invoice_id"],
        "invoice_path": pkg["invoice_path"],
        "total_due": pkg["total_due"],
        "activepieces_webhook": wh_status,
    }


if __name__ == "__main__":
    sample = {
        "client_name": "Yuva Educational Institutions",
        "source": "GMB",
        "vertical": "Education & Admissions",
        "country": "India",
        "website": "https://yuvaedu.org",
        "has_gmb": True,
        "rating": 4.5,
        "reviews": 40,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "phone": "918121921246",
    }
    print(json.dumps(run_vriddhi_2050_suite(sample, currency="INR"), indent=2))
