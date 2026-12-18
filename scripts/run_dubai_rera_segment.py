import csv
import json
import os
import ssl
import urllib.request
from pathlib import Path
from painpoint_gap_engine import analyze_lead_pain_points, dispatch_safe_mode
from quality_report_and_invoice import generate_quality_report_and_invoice

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "dubai_rera_leads.csv"
WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)

DUBAI_RERA_LEADS = [
    {
        "lead_id": "DXB-RERA-001",
        "client_name": "BKB Signature Properties",
        "source": "LinkedIn",
        "model": "B2B",
        "vertical": "Real Estate & PropTech",
        "country": "UAE_GCC",
        "region": "Business Bay, Dubai, UAE",
        "phone": "918121921246",
        "contact_phone": "+971 56 909 0563",
        "email": "info@bkbsignatureproperties.com",
        "website": "https://bkbsignatureproperties.com",
        "has_gmb": True,
        "rating": 4.8,
        "reviews": 45,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "Dubai RERA Real Estate (ORN 95485) | GAP_WHATSAPP_INVESTOR_FUNNEL",
    },
    {
        "lead_id": "DXB-RERA-002",
        "client_name": "Stradom Real Estate",
        "source": "LinkedIn",
        "model": "B2B",
        "vertical": "Real Estate & PropTech",
        "country": "UAE_GCC",
        "region": "Barsha Heights (TECOM), Dubai, UAE",
        "phone": "918121921246",
        "contact_phone": "+971 58 550 5288",
        "email": "admin@stradom.ae",
        "website": "https://stradom.ae",
        "has_gmb": True,
        "rating": 4.7,
        "reviews": 30,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "Dubai RERA Real Estate (ORN 44825) | GAP_AEO_GEO_PROPERTY_SCHEMA",
    },
    {
        "lead_id": "DXB-RERA-003",
        "client_name": "AKT Real Estate",
        "source": "GMB",
        "model": "B2C",
        "vertical": "Real Estate & PropTech",
        "country": "UAE_GCC",
        "region": "Business Bay, Dubai, UAE",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.aktrealestate.ae/en",
        "has_gmb": True,
        "rating": 4.8,
        "reviews": 90,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "Dubai RERA Real Estate (ORN 15673) | GAP_INSTANT_CALLBACK_BOOKING",
    },
    {
        "lead_id": "DXB-RERA-004",
        "client_name": "Aarna Real Estate",
        "source": "GMB",
        "model": "B2B",
        "vertical": "Real Estate & PropTech",
        "country": "UAE_GCC",
        "region": "Dubai, UAE",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.aarnaproperties.com/about",
        "has_gmb": True,
        "rating": 4.6,
        "reviews": 35,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "Dubai RERA Real Estate | GAP_MULTI_SERVICE_FUNNEL_GEO",
    },
    {
        "lead_id": "DXB-RERA-005",
        "client_name": "Valera Living Real Estate",
        "source": "GMB",
        "model": "B2C",
        "vertical": "Real Estate & PropTech",
        "country": "UAE_GCC",
        "region": "Dubai, UAE (DLD Office 55040)",
        "phone": "918121921246",
        "contact_phone": "+971 50 444 2489",
        "email": "Altheeb1111@hotmail.com",
        "website": "https://dubailand.gov.ae",
        "has_gmb": True,
        "rating": 4.5,
        "reviews": 15,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "Dubai DLD/RERA Brokerage | GAP_DEDICATED_WEBSITE_AND_AUTOMATION",
    },
]

with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["lead_id", "client_name", "region", "contact_phone", "email", "website", "niche"],
    )
    writer.writeheader()
    for row in DUBAI_RERA_LEADS:
        writer.writerow({k: row.get(k, "") for k in writer.fieldnames})

try:
    import certifi
    ctx = ssl.create_default_context(cafile=certifi.where())
except Exception:
    ctx = ssl._create_unverified_context()

for lead in DUBAI_RERA_LEADS:
    pain_res = analyze_lead_pain_points(lead)
    wh_status = dispatch_safe_mode(pain_res, phone=lead["phone"])
    pkg = generate_quality_report_and_invoice(
        client_name=lead["client_name"],
        website=lead["website"],
        vertical=lead["vertical"],
        market="UAE_GCC",
        currency="AED",
        setup_fee=3500,
        retainer_amount=5500,
        tax_rate_pct=5.0,
    )
    print(json.dumps({
        "lead_id": lead["lead_id"],
        "client": lead["client_name"],
        "scores": pkg["scores"],
        "invoice_id": pkg["invoice_id"],
        "total_due": pkg["total_due"],
        "webhook": wh_status,
    }, indent=2))
