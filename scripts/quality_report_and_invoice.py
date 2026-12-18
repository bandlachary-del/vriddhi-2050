import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from seo_aeo_geo_auditor import audit_website

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
INVOICES_DIR = BASE_DIR / "invoices"


def generate_quality_report_and_invoice(
    client_name: str,
    website: str,
    vertical: str = "Digital Growth & Automation",
    market: str = "India",
    currency: str = "INR",
    retainer_amount: int = 25000,
    setup_fee: int = 15000,
    tax_rate_pct: float = 18.0,
) -> dict:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    INVOICES_DIR.mkdir(parents=True, exist_ok=True)

    now_dt = datetime.now(timezone.utc)
    stamp = now_dt.strftime("%Y%m%d_%H%M%S")
    period = now_dt.strftime("%B %Y")
    slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in f"{client_name}_{stamp}")

    audit = audit_website(website)
    subtotal = setup_fee + retainer_amount
    tax_amount = round(subtotal * (tax_rate_pct / 100.0), 2)
    total_due = round(subtotal + tax_amount, 2)
    invoice_id = f"VRD-INV-{now_dt.strftime('%Y%m')}-{abs(hash(client_name + stamp)) % 9000 + 1000}"

    quality_report_path = REPORTS_DIR / f"{slug}_QUALITY_REPORT.md"
    invoice_path = INVOICES_DIR / f"{slug}_{invoice_id}_INVOICE.md"

    report_md = f"""# Vriddhi Standardized Client Quality Report
- **Client:** {client_name}
- **Target URL:** {audit.get("url", website)}
- **Vertical / Market:** {vertical} | {market}
- **Audit Period:** {period} ({now_dt.strftime("%Y-%m-%d %H:%M UTC")})
- **Status:** Draft / Safe-Mode Verified

## 1. Search & AI Visibility Scores
| Metric | Score | Target Benchmark | Status |
| :--- | :---: | :---: | :--- |
| **SEO (Technical & On-Page)** | {audit.get("seo_score", 0)}/100 | >= 80/100 | {"Pass" if audit.get("seo_score", 0) >= 80 else "Action Needed"} |
| **AEO (Answer Engine)** | {audit.get("aeo_score", 0)}/100 | >= 75/100 | {"Pass" if audit.get("aeo_score", 0) >= 75 else "Action Needed"} |
| **GEO (Generative Engine)** | {audit.get("geo_score", 0)}/100 | >= 75/100 | {"Pass" if audit.get("geo_score", 0) >= 75 else "Action Needed"} |
| **Overall Readiness** | {audit.get("overall_score", 0)}/100 | >= 78/100 | {"Healthy" if audit.get("overall_score", 0) >= 78 else "Needs Optimization"} |

## 2. Technical & Content Diagnostics
- **Reachable:** {audit.get("reachable", False)} (Latency: {audit.get("latency_ms", "N/A")} ms)
- **Title Tag:** {audit.get("title") or "Missing"}
- **H1 Count:** {audit.get("h1_count", 0)} | **Word Count:** {audit.get("word_count", 0)}
- **Schema Types Detected:** {", ".join(audit.get("schema_types", [])) or "None"}

## 3. Priority Action Items
{chr(10).join(f"- {item}" for item in audit.get("findings", []))}
"""

    invoice_md = f"""# Client Invoice — {invoice_id}
- **Issued By:** Vriddhi (partnered with zavianglobal.com)
- **Billed To:** {client_name} ({market})
- **Billing Period:** {period}
- **Generated (UTC):** {now_dt.strftime("%Y-%m-%d %H:%M:%S")}
- **Currency:** {currency}

## Line Items
| Description | Qty | Rate ({currency}) | Amount ({currency}) |
| :--- | :---: | ---: | ---: |
| Setup & SEO + AEO + GEO Implementation ({website}) | 1 | {setup_fee:,.2f} | {setup_fee:,.2f} |
| Monthly Growth, Automation & Reporting Retainer | 1 | {retainer_amount:,.2f} | {retainer_amount:,.2f} |

## Summary
- **Subtotal:** {currency} {subtotal:,.2f}
- **Tax ({tax_rate_pct:.1f}%):** {currency} {tax_amount:,.2f}
- **Total Due:** **{currency} {total_due:,.2f}**
- **Payment Terms:** Net 7 days upon milestone/monthly report delivery.
"""

    quality_report_path.write_text(report_md, encoding="utf-8")
    invoice_path.write_text(invoice_md, encoding="utf-8")

    return {
        "client_name": client_name,
        "website": audit.get("url", website),
        "scores": {
            "seo": audit.get("seo_score", 0),
            "aeo": audit.get("aeo_score", 0),
            "geo": audit.get("geo_score", 0),
            "overall": audit.get("overall_score", 0),
        },
        "quality_report_path": str(quality_report_path),
        "invoice_id": invoice_id,
        "invoice_path": str(invoice_path),
        "total_due": f"{currency} {total_due:,.2f}",
    }


if __name__ == "__main__":
    cname = sys.argv[1] if len(sys.argv) > 1 else "Yuva Educational Institutions"
    site = sys.argv[2] if len(sys.argv) > 2 else "https://yuvaedu.org"
    vert = sys.argv[3] if len(sys.argv) > 3 else "Education & Admissions"
    mkt = sys.argv[4] if len(sys.argv) > 4 else "India"
    curr = sys.argv[5] if len(sys.argv) > 5 else "INR"
    out = generate_quality_report_and_invoice(cname, site, vert, mkt, curr)
    print(json.dumps(out, indent=2))
