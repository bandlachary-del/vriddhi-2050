from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.request
from pathlib import Path


DEFAULT_LEADS = [
    {
        "client_name": "Radiant by Science",
        "niche": "Aesthetic & Dermatology Clinic",
        "region": "Hyderabad, Telangana, India",
        "whatsapp_number": "+918121921246",
        "primary_cta": "Book Skin & Aesthetic Consultation",
    },
    {
        "client_name": "Banjara Dental & Ortho Care",
        "niche": "Dental & Orthodontic Clinic",
        "region": "Hyderabad, Telangana, India",
        "whatsapp_number": "+918121921246",
        "primary_cta": "Book Appointment Today",
    },
    {
        "client_name": "Marina Bay Realty Advisors",
        "niche": "Residential & Off-Plan Real Estate",
        "region": "Dubai, UAE",
        "whatsapp_number": "+918121921246",
        "primary_cta": "Request Property Brochure & Viewing",
    },
]


def load_leads_from_csv(csv_path: Path) -> list[dict]:
    leads: list[dict] = []
    with csv_path.open("r", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = (row.get("client_name") or row.get("name") or row.get("title") or "").strip()
            website = (row.get("website") or row.get("existing_url") or "").strip()
            # Only generate greenfield sites for GMB leads without an existing website
            if not name or website:
                continue
            leads.append(
                {
                    "client_name": name,
                    "niche": (row.get("niche") or row.get("category") or "Local Business").strip(),
                    "region": (row.get("region") or row.get("city") or "Hyderabad, Telangana, India").strip(),
                    "whatsapp_number": (row.get("whatsapp_number") or row.get("phone") or "+918121921246").strip(),
                    "primary_cta": (row.get("primary_cta") or "Book Free Consultation").strip(),
                }
            )
    return leads


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch-generate websites for GMB leads without websites.")
    parser.add_argument("--csv", dest="csv_path", default="", help="Optional input CSV of GMB leads")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8097/websites/batch-gmb")
    parser.add_argument("--no-omniroute", action="store_true")
    args = parser.parse_args()

    if args.csv_path:
        leads = load_leads_from_csv(Path(args.csv_path))
    else:
        leads = DEFAULT_LEADS

    if not leads:
        print("No GMB leads without websites found to generate.")
        return 0

    payload = json.dumps(
        {
            "leads": leads,
            "use_omniroute": not args.no_omniroute,
            "credit_cost_per_site": 2,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        args.endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    print(f"Generated {data.get('generated_count', 0)} websites")
    print(f"CSV log:  {data.get('csv_log_path')}")
    print(f"JSON log: {data.get('json_log_path')}")
    for item in data.get("results", []):
        print(f" - {item['client_name']} ({item['region']}): {item['full_preview_url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
