import csv
import json
import os
import re
import ssl
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from painpoint_gap_engine import analyze_lead_pain_points
from quality_report_and_invoice import generate_quality_report_and_invoice

BASE_DIR = Path(__file__).resolve().parent.parent
CLIENTS_DIR = BASE_DIR / "clients"
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
INVOICES_DIR = BASE_DIR / "invoices"
LEDGER_FILE = DATA_DIR / "multi_tenant_ledger.jsonl"

WEBHOOK_URL = os.getenv(
    "ACTIVEPIECES_GMB_WEBHOOK",
    "https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4",
)
SAFE_MODE = os.getenv("SAFE_MODE", "true").lower() != "false"
SANDBOX_PHONE = os.getenv("VRIDDHI_SANDBOX_PHONE", "918121921246")

REGION_BILLING = {
    "India": {"currency": "INR", "setup_fee": 15000, "retainer": 25000, "tax_pct": 18.0},
    "UAE_GCC": {"currency": "AED", "setup_fee": 3500, "retainer": 5500, "tax_pct": 5.0},
    "USA_Canada": {"currency": "USD", "setup_fee": 1200, "retainer": 2000, "tax_pct": 0.0},
    "UK_Europe": {"currency": "GBP", "setup_fee": 950, "retainer": 1600, "tax_pct": 20.0},
    "APAC": {"currency": "SGD", "setup_fee": 1400, "retainer": 2400, "tax_pct": 9.0},
}


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return cleaned or "vriddhi_client"


def _ssl_context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def atomic_write_text(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def post_with_retry(url: str, payload: dict, retries: int = 3) -> str:
    body = json.dumps(payload).encode("utf-8")
    last_err = "unknown"
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Vriddhi-MultiTenant-Engine/2.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15, context=_ssl_context()) as resp:
                return f"HTTP_{resp.status}"
        except Exception as exc:
            last_err = str(exc)
            if attempt < retries:
                time.sleep(1.5 * attempt)
    return f"FAILED_AFTER_{retries}_TRIES ({last_err})"


def provision_tenant(client: dict) -> dict:
    name = client.get("client_name", "Vriddhi Client").strip()
    slug = slugify(name)
    tdir = CLIENTS_DIR / slug
    tdir.mkdir(parents=True, exist_ok=True)

    country = client.get("country", "India")
    billing = REGION_BILLING.get(country, REGION_BILLING["India"])
    tenant_cfg = {
        "tenant_slug": slug,
        "client_name": name,
        "model": client.get("model", "B2C"),
        "vertical": client.get("vertical", "Multi-Service Growth"),
        "country": country,
        "region": client.get("region", country),
        "website": client.get("website", ""),
        "services_enabled": [
            "lead_scraping_enrichment",
            "seo_aeo_geo_audit",
            "pain_point_gap_triage",
            "web_funnel_and_schema_pack",
            "safe_mode_multichannel_outreach",
            "standardized_quality_report",
            "standardized_client_invoice",
        ],
        "billing_defaults": billing,
        "safe_mode": SAFE_MODE,
        "sandbox_phone": SANDBOX_PHONE,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    atomic_write_text(tdir / "tenant.json", json.dumps(tenant_cfg, indent=2))
    return tenant_cfg


def collect_all_clients() -> list[dict]:
    by_key: dict[str, dict] = {}

    def add_client(item: dict):
        cname = (item.get("client_name") or "").strip()
        if not cname:
            return
        key = slugify(cname)
        if key not in by_key:
            by_key[key] = item

    wl_file = DATA_DIR / "jarvis_watchlist.json"
    if wl_file.exists():
        try:
            for row in json.loads(wl_file.read_text(encoding="utf-8")):
                if isinstance(row, dict):
                    add_client(row)
        except Exception:
            pass

    for csv_path in sorted(DATA_DIR.glob("*.csv")):
        try:
            with csv_path.open(encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    cname = (r.get("client_name") or r.get("Business Name") or "").strip()
                    if not cname:
                        continue
                    add_client({
                        "client_name": cname,
                        "source": csv_path.stem,
                        "model": "B2B" if "rera" in csv_path.stem.lower() else ("D2C" if "d2c" in csv_path.stem.lower() else "B2C"),
                        "vertical": r.get("niche") or r.get("Category") or "General Growth",
                        "country": "UAE_GCC" if "dubai" in csv_path.stem.lower() else ("USA_Canada" if "usa" in csv_path.stem.lower() else "India"),
                        "region": r.get("region") or r.get("Address") or "Global",
                        "website": r.get("website") or r.get("Website") or "",
                        "has_gmb": True,
                        "rating": float(r.get("rating") or r.get("Rating") or 4.5),
                        "reviews": int(float(r.get("reviews") or r.get("Reviews") or 20)),
                        "has_whatsapp_auto": False,
                        "has_linkedin_presence": True,
                        "phone": SANDBOX_PHONE,
                    })
        except Exception:
            continue

    if not by_key:
        add_client({
            "client_name": "Yuva Educational Institutions",
            "model": "B2C",
            "source": "GMB",
            "vertical": "Education & EdTech",
            "country": "India",
            "region": "Hyderabad, India",
            "website": "https://yuvaedu.org",
            "has_gmb": True,
            "rating": 4.5,
            "reviews": 40,
            "has_whatsapp_auto": False,
            "has_linkedin_presence": True,
            "phone": SANDBOX_PHONE,
        })

    return list(by_key.values())


def run_all_clients_robust(limit: int | None = None) -> dict:
    clients = collect_all_clients()
    if limit is not None:
        clients = clients[:limit]

    results = []
    for idx, client in enumerate(clients, start=1):
        try:
            tcfg = provision_tenant(client)
            pain = analyze_lead_pain_points(client)
            billing = tcfg["billing_defaults"]
            pkg = generate_quality_report_and_invoice(
                client_name=tcfg["client_name"],
                website=tcfg["website"],
                vertical=tcfg["vertical"],
                market=tcfg["country"],
                currency=billing["currency"],
                setup_fee=billing["setup_fee"],
                retainer_amount=billing["retainer"],
                tax_rate_pct=billing["tax_pct"],
            )

            # Move generated report & invoice into tenant-isolated folders while keeping paths clean
            t_rep_dir = REPORTS_DIR / tcfg["tenant_slug"]
            t_inv_dir = INVOICES_DIR / tcfg["tenant_slug"]
            t_rep_dir.mkdir(parents=True, exist_ok=True)
            t_inv_dir.mkdir(parents=True, exist_ok=True)

            src_rep = Path(pkg["quality_report_path"])
            src_inv = Path(pkg["invoice_path"])
            dst_rep = t_rep_dir / src_rep.name
            dst_inv = t_inv_dir / src_inv.name
            if src_rep.exists():
                os.replace(src_rep, dst_rep)
            if src_inv.exists():
                os.replace(src_inv, dst_inv)

            target_phone = SANDBOX_PHONE if SAFE_MODE else (client.get("phone") or SANDBOX_PHONE)
            hook_payload = {
                "stage": "vriddhi_all_service_cycle",
                "tenant_slug": tcfg["tenant_slug"],
                "client_name": tcfg["client_name"],
                "model": tcfg["model"],
                "vertical": tcfg["vertical"],
                "market": tcfg["country"],
                "website": tcfg["website"],
                "recipient_phone": target_phone,
                "scores": pkg["scores"],
                "pain_points": pain["pain_points"][:3],
                "invoice_id": pkg["invoice_id"],
                "total_due": pkg["total_due"],
                "report_path": str(dst_rep),
                "invoice_path": str(dst_inv),
                "safe_mode": SAFE_MODE,
                "approved": False,
            }
            wh_status = post_with_retry(WEBHOOK_URL, hook_payload) if WEBHOOK_URL else "NO_WEBHOOK_CONFIGURED"

            summary = {
                "index": idx,
                "tenant_slug": tcfg["tenant_slug"],
                "client_name": tcfg["client_name"],
                "model": tcfg["model"],
                "vertical": tcfg["vertical"],
                "market": tcfg["country"],
                "scores": pkg["scores"],
                "invoice_id": pkg["invoice_id"],
                "total_due": pkg["total_due"],
                "quality_report": str(dst_rep),
                "invoice_file": str(dst_inv),
                "webhook_status": wh_status,
                "status": "OK",
            }
        except Exception as exc:
            summary = {
                "index": idx,
                "client_name": client.get("client_name", "Unknown"),
                "status": "ERROR",
                "error": str(exc),
            }

        results.append(summary)
        with LEDGER_FILE.open("a", encoding="utf-8") as lf:
            lf.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), **summary}) + "\n")

    ok_count = sum(1 for r in results if r.get("status") == "OK")
    return {
        "engine": "VRIDDHI Multi-Tenant All-Service Engine",
        "total_clients_processed": len(results),
        "succeeded": ok_count,
        "failed": len(results) - ok_count,
        "safe_mode": SAFE_MODE,
        "results": results,
    }


if __name__ == "__main__":
    import sys
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else None
    print(json.dumps(run_all_clients_robust(limit=max_n), indent=2))
