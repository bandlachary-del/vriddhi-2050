import csv
import json
import os
import ssl
import urllib.request
from pathlib import Path
from painpoint_gap_engine import analyze_lead_pain_points, dispatch_safe_mode
from quality_report_and_invoice import generate_quality_report_and_invoice

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)

HYD_CLINICS = [
    {
        "lead_id": "HYD-CLN-001",
        "client_name": "The Dental Specialists Banjara Hills",
        "source": "Practo",
        "model": "B2C",
        "vertical": "Healthcare & Aesthetics",
        "country": "India",
        "region": "Banjara Hills, Hyderabad, India",
        "phone": "918121921246",
        "contact_phone": "+91 9000021174",
        "email": "",
        "website": "https://www.thedentalspecialists.in/department-of-pedodonitics",
        "has_gmb": True,
        "rating": 5.0,
        "reviews": 3219,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "Pediatric & Speciality Dental Hyderabad | GAP_WHATSAPP_BOOKING_RECALL",
    },
    {
        "lead_id": "HYD-CLN-002",
        "client_name": "Teethmate Speciality Dental Clinic",
        "source": "Practo",
        "model": "B2C",
        "vertical": "Healthcare & Aesthetics",
        "country": "India",
        "region": "Padmarao Nagar, Hyderabad, India",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.practo.com/hyderabad/clinics/pediatric-dental-clinics",
        "has_gmb": True,
        "rating": 5.0,
        "reviews": 762,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "Pediatric Dental Hyderabad | GAP_INSTANT_PARENT_FOLLOWUP",
    },
    {
        "lead_id": "HYD-CLN-003",
        "client_name": "Clips & Implants Dental Studio",
        "source": "Practo",
        "model": "B2C",
        "vertical": "Healthcare & Aesthetics",
        "country": "India",
        "region": "Manikonda, Hyderabad, India",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.practo.com/hyderabad/clinics/pediatric-dental-clinics",
        "has_gmb": True,
        "rating": 5.0,
        "reviews": 446,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "Dental & Pediatric Clinic Hyderabad | GAP_AEO_GEO_LOCAL_FUNNEL",
    },
    {
        "lead_id": "HYD-CLN-004",
        "client_name": "Partha Dental Skin & Hair Clinic",
        "source": "GMB",
        "model": "B2C",
        "vertical": "Healthcare & Aesthetics",
        "country": "India",
        "region": "Kukatpally & Ameerpet, Hyderabad, India",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.justdial.com/Hyderabad/Pediatric-Dental-Clinics/nct-16010726",
        "has_gmb": True,
        "rating": 4.3,
        "reviews": 1300,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "Dental, Skin & Hair Hyderabad | GAP_MULTI_BRANCH_RECALL_BOT",
    },
    {
        "lead_id": "HYD-CLN-005",
        "client_name": "Smile N Glow Dental & Skin Hospital",
        "source": "Practo",
        "model": "B2C",
        "vertical": "Healthcare & Aesthetics",
        "country": "India",
        "region": "Karkhana, Hyderabad, India",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.practo.com/hyderabad/pediatric-dentist/uppal",
        "has_gmb": True,
        "rating": 4.8,
        "reviews": 150,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "Dental & Skin Clinic Hyderabad | GAP_REVIEW_AND_APPOINTMENT_BOT",
    },
]

USA_D2C_BRANDS = [
    {
        "lead_id": "USA-D2C-001",
        "client_name": "The Nue Co.",
        "source": "Directory",
        "model": "D2C",
        "vertical": "E-Commerce & D2C Brands",
        "country": "USA_Canada",
        "region": "United States (D2C Skincare & Wellness)",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://vervaunt.com/12-inspiring-health-beauty-brands",
        "has_gmb": False,
        "rating": 4.7,
        "reviews": 120,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "USA D2C Skincare & Wellness | GAP_GEO_PRODUCT_SCHEMA_RETENTION",
    },
    {
        "lead_id": "USA-D2C-002",
        "client_name": "Snif",
        "source": "Directory",
        "model": "D2C",
        "vertical": "E-Commerce & D2C Brands",
        "country": "USA_Canada",
        "region": "United States (D2C Personal Care & Wellness)",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://vervaunt.com/12-inspiring-health-beauty-brands",
        "has_gmb": False,
        "rating": 4.8,
        "reviews": 95,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "USA D2C Personal Care & Wellness | GAP_AEO_QUIZ_BUNDLE_FLOW",
    },
    {
        "lead_id": "USA-D2C-003",
        "client_name": "Foria",
        "source": "Trustpilot",
        "model": "D2C",
        "vertical": "E-Commerce & D2C Brands",
        "country": "USA_Canada",
        "region": "United States (D2C Botanical Wellness)",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.trustpilot.com/categories/personal_care?page=246/",
        "has_gmb": False,
        "rating": 4.5,
        "reviews": 80,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "USA D2C Wellness | GAP_REPEAT_ORDER_AND_AEO_FAQ",
    },
    {
        "lead_id": "USA-D2C-004",
        "client_name": "Hyperion Herbs",
        "source": "Trustpilot",
        "model": "D2C",
        "vertical": "E-Commerce & D2C Brands",
        "country": "USA_Canada",
        "region": "United States (D2C Herbal & Wellness)",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.trustpilot.com/categories/personal_care?page=246/",
        "has_gmb": False,
        "rating": 4.9,
        "reviews": 65,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": False,
        "niche": "USA D2C Wellness & Supplements | GAP_REFILL_AUTOMATION_AND_GEO",
    },
    {
        "lead_id": "USA-D2C-005",
        "client_name": "Bombay & Cedar",
        "source": "Trustpilot",
        "model": "D2C",
        "vertical": "E-Commerce & D2C Brands",
        "country": "USA_Canada",
        "region": "United States (D2C Skincare & Beauty)",
        "phone": "918121921246",
        "contact_phone": "",
        "email": "",
        "website": "https://www.trustpilot.com/categories/personal_care?page=246/",
        "has_gmb": False,
        "rating": 4.4,
        "reviews": 55,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": True,
        "niche": "USA D2C Skincare & Beauty | GAP_RETENTION_AND_REVIEW_FLOW",
    },
]

def write_csv(path: Path, rows: list[dict]):
    fields = ["lead_id", "client_name", "region", "contact_phone", "email", "website", "niche"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})

write_csv(DATA_DIR / "hyderabad_clinics_leads.csv", HYD_CLINICS)
write_csv(DATA_DIR / "usa_d2c_skincare_wellness_leads.csv", USA_D2C_BRANDS)

for lead in HYD_CLINICS:
    pain_res = analyze_lead_pain_points(lead)
    wh_status = dispatch_safe_mode(pain_res, phone=lead["phone"])
    pkg = generate_quality_report_and_invoice(
        client_name=lead["client_name"],
        website=lead["website"],
        vertical=lead["vertical"],
        market="India",
        currency="INR",
        setup_fee=15000,
        retainer_amount=25000,
        tax_rate_pct=18.0,
    )
    print(json.dumps({
        "segment": "HYD_CLINICS",
        "lead_id": lead["lead_id"],
        "client": lead["client_name"],
        "scores": pkg["scores"],
        "invoice_id": pkg["invoice_id"],
        "total_due": pkg["total_due"],
        "webhook": wh_status,
    }, indent=2))

for lead in USA_D2C_BRANDS:
    pain_res = analyze_lead_pain_points(lead)
    wh_status = dispatch_safe_mode(pain_res, phone=lead["phone"])
    pkg = generate_quality_report_and_invoice(
        client_name=lead["client_name"],
        website=lead["website"],
        vertical=lead["vertical"],
        market="USA_Canada",
        currency="USD",
        setup_fee=1200,
        retainer_amount=2000,
        tax_rate_pct=0.0,
    )
    print(json.dumps({
        "segment": "USA_D2C_SKINCARE_WELLNESS",
        "lead_id": lead["lead_id"],
        "client": lead["client_name"],
        "scores": pkg["scores"],
        "invoice_id": pkg["invoice_id"],
        "total_due": pkg["total_due"],
        "webhook": wh_status,
    }, indent=2))
