import csv
import json
import os
import ssl
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "dental_leads_dubai_usa.csv"
WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)

LEADS = [
    {
        "lead_id": "DXB-DEN-001",
        "client_name": "Pearl Dental Clinic - Jumeirah",
        "niche": "Dental Clinic Dubai | GAP_WHATSAPP_RECALL_BOT",
        "region": "Jumeirah 3, Dubai, UAE",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.practo.com/dubai/clinics/dental-clinics",
        "rating": "5.0",
        "reviews": "23",
    },
    {
        "lead_id": "DXB-DEN-002",
        "client_name": "Pearl Dental Clinic - Business Bay",
        "niche": "Dental Clinic Dubai | GAP_WHATSAPP_RECALL_BOT",
        "region": "Business Bay, Dubai, UAE",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.practo.com/dubai/clinics/dental-clinics",
        "rating": "5.0",
        "reviews": "61",
    },
    {
        "lead_id": "DXB-DEN-003",
        "client_name": "Hellenic Dental Clinic",
        "niche": "Dental Clinic Dubai | GAP_AEO_GEO_SCHEMA",
        "region": "Al Bada'a, Dubai, UAE",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.practo.com/dubai/clinics/dental-clinics",
        "rating": "5.0",
        "reviews": "85",
    },
    {
        "lead_id": "DXB-DEN-004",
        "client_name": "The Dental Studio Palm Jumeirah",
        "niche": "Dental Clinic Dubai | GAP_INSTANT_BOOKING",
        "region": "Palm Jumeirah, Dubai, UAE",
        "recipient_phone": "918121921246",
        "email": "palm@thedentalstudio.ae",
        "preview_url": "https://www.thedentalstudio.ae/reviews/",
        "rating": "4.9",
        "reviews": "120",
    },
    {
        "lead_id": "DXB-DEN-005",
        "client_name": "Dr. Michael's Dental Clinic",
        "niche": "Dental Clinic Dubai | GAP_AI_RECEPTION_BOT",
        "region": "Umm Suqeim 1, Dubai, UAE",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.dentavacation.com/clinics/dentists/uae/",
        "rating": "4.9",
        "reviews": "851",
    },
    {
        "lead_id": "DXB-DEN-006",
        "client_name": "Shams Dental Clinic",
        "niche": "Dental Clinic Dubai | GAP_GEO_ENTITY_SCHEMA",
        "region": "Jumeirah 1, Dubai, UAE",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.dentavacation.com/clinics/dentists/uae/",
        "rating": "5.0",
        "reviews": "296",
    },
    {
        "lead_id": "USA-DEN-001",
        "client_name": "Advanced Dentistry Lewisville",
        "niche": "Dental Clinics USA | GAP_24_7_BOOKING_FOLLOWUP",
        "region": "Lewisville, TX, USA",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.whatclinic.com/dentists/us",
        "rating": "4.6",
        "reviews": "9",
    },
    {
        "lead_id": "USA-DEN-002",
        "client_name": "Da Vinci Dental Bellevue",
        "niche": "Dental Clinics USA | GAP_AEO_FAQ_VENEERS",
        "region": "Bellevue, WA, USA",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.whatclinic.com/dentists/us",
        "rating": "4.8",
        "reviews": "25",
    },
    {
        "lead_id": "USA-DEN-003",
        "client_name": "Luminous Dental Las Vegas",
        "niche": "Dental Clinics USA | GAP_INSURANCE_LEAD_FUNNEL",
        "region": "Las Vegas, NV, USA",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.whatclinic.com/dentists/us",
        "rating": "4.7",
        "reviews": "30",
    },
    {
        "lead_id": "USA-DEN-004",
        "client_name": "Bella VIP Dental Murrieta",
        "niche": "Dental Clinics USA | GAP_REVIEW_VELOCITY",
        "region": "Murrieta, CA, USA",
        "recipient_phone": "918121921246",
        "email": "",
        "preview_url": "https://www.whatclinic.com/dentists/us",
        "rating": "4.5",
        "reviews": "1",
    },
]

with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["lead_id", "client_name", "niche", "region", "recipient_phone", "email", "preview_url", "rating", "reviews"],
    )
    writer.writeheader()
    writer.writerows(LEADS)

try:
    import certifi
    ctx = ssl.create_default_context(cafile=certifi.where())
except Exception:
    ctx = ssl._create_unverified_context()

for item in LEADS:
    body = json.dumps({
        **item,
        "outreach_message": f"Audit & growth preview ready for {item['client_name']} ({item['region']}).",
        "safe_mode": True,
        "approved": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        WEBHOOK_URL,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "Vriddhi-Automation/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        print(f"{item['lead_id']} | {item['client_name']} -> HTTP {resp.status}")
