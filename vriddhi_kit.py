#!/usr/bin/env python3
"""
Vriddhi 2050 Complete Audit Kit CLI
- Checks HTTP headers, robots.txt, sitemap.xml, GTM, Meta Pixel, GA4, WhatsApp CTA, JSON-LD
- Maps findings to LEAK-* codes + TOFU/MOFU/BOFU readiness
- Exports JSON report + Markdown scorecard + optional Do's & Don'ts HTML/PDF
"""

import argparse
import csv
import html
import json
import os
import re
import shutil
import ssl
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional

UA = "Vriddhi2050-AuditKit/2.0 (+https://bandlachary-del.github.io/vriddhi-2050/)"
SAFE_MODE_PHONE = "918121921246"


class AuditHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.in_h1 = False
        self.in_script = False
        self.script_type = ""
        self.title_parts: List[str] = []
        self.h1_parts: List[str] = []
        self.script_buf: List[str] = []
        self.ld_blocks: List[str] = []
        self.scripts_src: List[str] = []
        self.meta_desc: Optional[str] = None
        self.canonical: Optional[str] = None
        self.img_total = 0
        self.img_missing_alt = 0
        self.has_whatsapp = False
        self.has_tel = False
        self.has_form = False

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "title":
            self.in_title = True
        elif t == "h1":
            self.in_h1 = True
        elif t == "meta" and a.get("name", "").lower() == "description":
            self.meta_desc = a.get("content", "").strip()
        elif t == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href", "").strip()
        elif t == "img":
            self.img_total += 1
            if not a.get("alt", "").strip():
                self.img_missing_alt += 1
        elif t == "form":
            self.has_form = True
        elif t == "a":
            href = a.get("href", "").lower()
            if "wa.me/" in href or "api.whatsapp.com" in href or "whatsapp.com/send" in href:
                self.has_whatsapp = True
            if href.startswith("tel:"):
                self.has_tel = True
        elif t == "script":
            self.in_script = True
            self.script_type = a.get("type", "").lower()
            self.script_buf = []
            if a.get("src"):
                self.scripts_src.append(a["src"])

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "h1":
            self.in_h1 = False
        elif t == "script" and self.in_script:
            raw = "".join(self.script_buf).strip()
            if self.script_type == "application/ld+json" and raw:
                self.ld_blocks.append(raw)
            self.in_script = False
            self.script_type = ""

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self.h1_parts.append(data)
        if self.in_script:
            self.script_buf.append(data)


def fetch(url: str, timeout: int = 15) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return {
                "ok": True,
                "status": resp.status,
                "final_url": resp.geturl(),
                "headers": {k.lower(): v for k, v in resp.headers.items()},
                "body": resp.read().decode("utf-8", errors="replace"),
                "error": None,
            }
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "final_url": url, "headers": {}, "body": "", "error": str(e)}
    except Exception as e:
        return {"ok": False, "status": None, "final_url": url, "headers": {}, "body": "", "error": str(e)}


def parse_json_ld(blocks: List[str]) -> Dict[str, Any]:
    types: List[str] = []
    valid = 0
    invalid = 0

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            t = node.get("@type")
            if isinstance(t, str):
                types.append(t)
            elif isinstance(t, list):
                types.extend(str(x) for x in t)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for x in node:
                walk(x)

    for raw in blocks:
        try:
            walk(json.loads(raw))
            valid += 1
        except Exception:
            invalid += 1
    return {"blocks": len(blocks), "valid": valid, "invalid": invalid, "types": sorted(set(types))}


def find_browser() -> Optional[str]:
    env_bin = os.environ.get("VRIDDHI_BROWSER")
    if env_bin and Path(env_bin).exists():
        return env_bin
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "brave-browser", "microsoft-edge"):
        found = shutil.which(name)
        if found:
            return found
    return None


def audit_target(row: Dict[str, str]) -> Dict[str, Any]:
    url = row.get("website", "").strip()
    if url and not url.startswith(("http://", "https://")):
        url = "https://" + url

    leaks: List[str] = []
    has_rating = str(row.get("has_rating", "yes")).lower() in ("1", "true", "yes", "y")
    has_reviews = str(row.get("has_reviews", "no")).lower() in ("1", "true", "yes", "y")

    if not url:
        leaks.append("LEAK-02" if has_rating else "LEAK-TECH")
        return {
            "company": row.get("company", "Unknown"),
            "source": row.get("source", "manual"),
            "vertical": row.get("vertical", "General"),
            "region": row.get("region", "India"),
            "website": None,
            "score": 25 if has_rating else 15,
            "website_standard": "missing",
            "tracking": {"gtm": False, "meta_pixel": False, "ga4": False},
            "leaks": leaks,
        }

    parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    home = fetch(url)
    robots = fetch(f"{origin}/robots.txt")
    sitemap = fetch(f"{origin}/sitemap.xml")

    p = AuditHTMLParser()
    if home["body"]:
        p.feed(home["body"])

    blob = (home["body"] + "\n" + "\n".join(p.scripts_src)).lower()
    gtm = "googletagmanager.com/gtm.js" in blob or "gtm-" in blob
    meta_pixel = "connect.facebook.net" in blob or "fbq(" in blob
    ga4 = "googletagmanager.com/gtag/js" in blob or "gtag(" in blob

    ld = parse_json_ld(p.ld_blocks)
    sitemap_urls = re.findall(r"<loc>(.*?)</loc>", sitemap["body"], flags=re.IGNORECASE)

    if not home["ok"] or home["status"] != 200:
        leaks.append("LEAK-TECH")
    if p.img_missing_alt > 0 or not sitemap_urls:
        leaks.append("LEAK-TECH")
    if not p.has_whatsapp:
        leaks.append("LEAK-SXO")
    if not ld["types"]:
        leaks.append("LEAK-AIO")
    if has_rating and not has_reviews:
        leaks.append("LEAK-01")
    elif has_rating and "AggregateRating" not in ld["types"]:
        leaks.append("LEAK-04")
    if robots["status"] != 200 or "bing" not in robots["body"].lower():
        leaks.append("LEAK-06")

    leaks = sorted(set(leaks))

    standard_checks = [bool(p.title_parts), bool(p.meta_desc), bool(p.h1_parts), bool(p.canonical), p.has_form, p.has_whatsapp]
    standard_ratio = sum(1 for x in standard_checks if x) / len(standard_checks)
    website_standard = "standard" if standard_ratio >= 0.8 else ("partial" if standard_ratio >= 0.4 else "substandard")

    score = 100
    if not p.title_parts: score -= 10
    if not p.meta_desc: score -= 10
    if not p.h1_parts: score -= 10
    if not p.canonical: score -= 5
    if not gtm: score -= 10
    if not meta_pixel: score -= 10
    if not p.has_whatsapp: score -= 15
    if not sitemap_urls: score -= 15
    if not ld["types"]: score -= 15
    score = max(0, score)

    return {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "company": row.get("company", parsed.netloc),
        "source": row.get("source", "multi"),
        "vertical": row.get("vertical", "General"),
        "region": row.get("region", "India"),
        "website": url,
        "http_status": home["status"],
        "score": score,
        "website_standard": website_standard,
        "on_page": {
            "title": " ".join("".join(p.title_parts).split()),
            "meta_description": p.meta_desc,
            "h1": " ".join("".join(p.h1_parts).split()),
            "canonical": p.canonical,
            "images_total": p.img_total,
            "images_missing_alt": p.img_missing_alt,
            "has_whatsapp": p.has_whatsapp,
            "has_tel": p.has_tel,
            "has_form": p.has_form,
        },
        "tracking": {"gtm": gtm, "meta_pixel": meta_pixel, "ga4": ga4},
        "crawl": {
            "robots_status": robots["status"],
            "sitemap_status": sitemap["status"],
            "sitemap_urls": len(sitemap_urls),
        },
        "json_ld": ld,
        "headers": {
            "server": home["headers"].get("server"),
            "hsts": "strict-transport-security" in home["headers"],
            "csp": "content-security-policy" in home["headers"],
        },
        "reputation_input": {"has_rating": has_rating, "has_reviews": has_reviews},
        "leaks": leaks,
        "funnel_focus": {
            "tofu": "Educational reels + Reddit/LinkedIn POV threads + short-tail awareness",
            "mofu": "Comparison guides + scorecard teardown email drip + WhatsApp FAQ flow",
            "bofu": "Intent landing page + ROI calculator + 1-to-1 Vriddhi MD appointment",
        },
    }


def write_dos_donts(reports: List[Dict[str, Any]], out_dir: Path, make_pdf: bool) -> None:
    primary = reports[0]
    target = html.escape(primary.get("website") or primary.get("company", "Target"))
    score = primary.get("score", 0)
    leaks = ", ".join(primary.get("leaks", [])) or "None"

    dos = [
        "Run neutral post-service review invites (no gating or incentives).",
        "Verify GTM DataLayer, GA4, and Meta Pixel/CAPI events on key funnels.",
        "Keep NAP and hours identical across GBP, LinkedIn, Practo, and Justdial.",
        "Deliver 3-step Scorecard (Email + WA + Voice) before MD booking.",
        "Keep SAFE MODE ON -> 918121921246 until webhooks pass QA.",
    ]
    donts = [
        "Do not inject fake or self-serving AggregateRating stars on client pages.",
        "Do not blast WhatsApp promos without explicit opt-in or template governance.",
        "Do not pitch identical TOFU/MOFU/BOFU copy across B2B, EdTech, and D2C.",
        "Do not skip SOP, rate-card tax rules, or retainer agreement before onboarding.",
        "Do not edit HTML in RTF/TextEdit mode.",
    ]

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Vriddhi Do's & Don'ts</title>
<style>
@page {{ size: A4; margin: 14mm; }}
body {{ font-family: -apple-system, sans-serif; color: #0f172a; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
.box {{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; }}
.do h2 {{ color: #15803d; margin: 0 0 8px; }}
.dont h2 {{ color: #b91c1c; margin: 0 0 8px; }}
</style></head><body>
<h1>Vriddhi 2050 — Do's &amp; Don'ts Playbook</h1>
<p><strong>Target:</strong> {target} &nbsp;|&nbsp; <strong>Score:</strong> {score}/100 &nbsp;|&nbsp; <strong>Leaks:</strong> {html.escape(leaks)}</p>
<div class="grid">
  <div class="box do"><h2>DO's</h2><ul>{"".join(f"<li>{html.escape(x)}</li>" for x in dos)}</ul></div>
  <div class="box dont"><h2>DON'Ts</h2><ul>{"".join(f"<li>{html.escape(x)}</li>" for x in donts)}</ul></div>
</div></body></html>"""

    html_path = out_dir / "dos_donts_report.html"
    pdf_path = out_dir / "dos_donts_report.pdf"
    html_path.write_text(page, encoding="utf-8")

    if make_pdf:
        browser = find_browser()
        if browser:
            subprocess.run(
                [browser, "--headless=new", "--disable-gpu", f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                check=False,
            )
            print(f"[PDF] Attempted: {pdf_path} (browser: {browser})")
        else:
            print(f"[PDF] No Chromium binary found; open {html_path} and Cmd+P -> Save as PDF.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="Single target URL")
    ap.add_argument("--csv", help="CSV with columns: company,website,source,vertical,region,has_rating,has_reviews")
    ap.add_argument("--out-dir", default="audit_out")
    ap.add_argument("--safe-phone", default=SAFE_MODE_PHONE)
    ap.add_argument("--pdf", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows: List[Dict[str, str]] = []
    if args.csv and Path(args.csv).exists():
        with open(args.csv, newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))
    if args.url:
        rows.append({"company": args.url, "website": args.url, "source": "cli", "vertical": "Healthcare", "region": "India", "has_rating": "yes", "has_reviews": "no"})
    if not rows:
        raise SystemExit("Pass --url or --csv")

    reports = [audit_target(r) for r in rows]
    (out_dir / "xray_audit_report.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")

    payload = {
        "safe_mode": True,
        "target_whatsapp": args.safe_phone,
        "sequence": ["scorecard_email_wa", "voice_nudge", "md_appointment", "sop_ratecard_agreement"],
        "leads_audited": len(reports),
        "primary": reports[0],
    }
    (out_dir / "activepieces_payload.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    for r in reports:
        print(f"{r['company']} | score={r['score']} | std={r['website_standard']} | GTM={r['tracking']['gtm']} | Pixel={r['tracking']['meta_pixel']} | leaks={r['leaks']}")

    write_dos_donts(reports, out_dir, args.pdf)


if __name__ == "__main__":
    main()
