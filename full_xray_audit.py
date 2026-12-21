#!/usr/bin/env python3
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional

USER_AGENT = "Vriddhi2050-XRayAuditor/1.0 (+https://bandlachary-del.github.io/vriddhi-2050/)"
TIMEOUT = 15


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.in_h1 = False
        self.in_ld_json = False
        self.title_parts: List[str] = []
        self.h1_parts: List[str] = []
        self.current_ld: List[str] = []
        self.ld_blocks: List[str] = []
        self.meta_desc: Optional[str] = None
        self.canonical: Optional[str] = None
        self.img_total = 0
        self.img_missing_alt = 0
        self.has_whatsapp = False
        self.has_tel = False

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
        elif t == "a":
            href = a.get("href", "").lower()
            if "wa.me/" in href or "api.whatsapp.com" in href:
                self.has_whatsapp = True
            if href.startswith("tel:"):
                self.has_tel = True
        elif t == "script" and a.get("type", "").lower() == "application/ld+json":
            self.in_ld_json = True
            self.current_ld = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "h1":
            self.in_h1 = False
        elif t == "script" and self.in_ld_json:
            self.in_ld_json = False
            raw = "".join(self.current_ld).strip()
            if raw:
                self.ld_blocks.append(raw)

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self.h1_parts.append(data)
        if self.in_ld_json:
            self.current_ld.append(data)


def fetch_url(url: str) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return {"ok": True, "status": resp.status, "final_url": resp.geturl(), "headers": headers, "body": body, "error": None}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "final_url": url, "headers": {}, "body": "", "error": str(e)}
    except Exception as e:
        return {"ok": False, "status": None, "final_url": url, "headers": {}, "body": "", "error": str(e)}


def extract_schema_types(ld_blocks: List[str]) -> Dict[str, Any]:
    found_types: List[str] = []
    valid_blocks = 0
    invalid_blocks = 0

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            t = node.get("@type")
            if isinstance(t, str):
                found_types.append(t)
            elif isinstance(t, list):
                found_types.extend(str(x) for x in t)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for raw in ld_blocks:
        try:
            data = json.loads(raw)
            valid_blocks += 1
            walk(data)
        except json.JSONDecodeError:
            invalid_blocks += 1

    return {"total_blocks": len(ld_blocks), "valid_blocks": valid_blocks, "invalid_blocks": invalid_blocks, "types": sorted(set(found_types))}


def audit_site(target_url: str) -> Dict[str, Any]:
    if not target_url.startswith(("http://", "https://")):
        target_url = "https://" + target_url
    parsed = urllib.parse.urlparse(target_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    home = fetch_url(target_url)
    robots = fetch_url(f"{origin}/robots.txt")
    sitemap = fetch_url(f"{origin}/sitemap.xml")

    parser = PageParser()
    if home["body"]:
        parser.feed(home["body"])

    title = " ".join("".join(parser.title_parts).split())
    h1 = " ".join("".join(parser.h1_parts).split())
    schema = extract_schema_types(parser.ld_blocks)
    sitemap_urls = re.findall(r"<loc>(.*?)</loc>", sitemap["body"], flags=re.IGNORECASE)

    leaks: List[str] = []
    if not home["ok"] or home["status"] != 200:
        leaks.append("LEAK-TECH: Homepage did not return HTTP 200")
    if not sitemap["ok"] or not sitemap_urls:
        leaks.append("LEAK-TECH: Missing or empty sitemap.xml")
    if parser.img_missing_alt > 0:
        leaks.append(f"LEAK-TECH: {parser.img_missing_alt}/{parser.img_total} images missing alt text")
    if not parser.has_whatsapp:
        leaks.append("LEAK-SXO: No WhatsApp (wa.me) CTA detected on homepage")
    if schema["total_blocks"] == 0:
        leaks.append("LEAK-AIO: No JSON-LD structured data found")
    elif not any(t in schema["types"] for t in ["FAQPage", "LocalBusiness", "MedicalClinic", "Organization"]):
        leaks.append("LEAK-AIO: Missing LocalBusiness/MedicalClinic/FAQPage schema")
    if "AggregateRating" not in schema["types"]:
        leaks.append("LEAK-04: No AggregateRating schema detected")

    score = 100
    if not title: score -= 10
    if not parser.meta_desc: score -= 10
    if not h1: score -= 10
    if not parser.canonical: score -= 5
    if not parser.has_whatsapp: score -= 15
    if not sitemap["ok"] or not sitemap_urls: score -= 15
    if schema["total_blocks"] == 0: score -= 20
    if parser.img_missing_alt > 0: score -= 10
    score = max(0, score)

    return {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "target_url": target_url,
        "final_url": home["final_url"],
        "http_status": home["status"],
        "error": home["error"],
        "seo_aeo_geo_score": score,
        "on_page": {
            "title": title,
            "meta_description": parser.meta_desc,
            "h1": h1,
            "canonical": parser.canonical,
            "images_total": parser.img_total,
            "images_missing_alt": parser.img_missing_alt,
            "has_whatsapp_cta": parser.has_whatsapp,
            "has_tel_link": parser.has_tel,
        },
        "headers": {
            "server": home["headers"].get("server"),
            "content_type": home["headers"].get("content-type"),
            "security": {k: (k in home["headers"]) for k in ["strict-transport-security", "content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy"]},
        },
        "crawl": {
            "robots_status": robots["status"],
            "robots_references_sitemap": "sitemap:" in robots["body"].lower(),
            "sitemap_status": sitemap["status"],
            "sitemap_url_count": len(sitemap_urls),
            "sample_sitemap_urls": sitemap_urls[:5],
        },
        "json_ld": schema,
        "leaks": leaks,
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 full_xray_audit.py <url>")
        sys.exit(1)
    report = audit_site(sys.argv[1])
    with open("xray_audit_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\nVriddhi 2050 X-Ray Audit — {report['target_url']}")
    print(f"HTTP Status: {report['http_status']} | Score: {report['seo_aeo_geo_score']}/100")
    print(f"Title: {report['on_page']['title'] or '(missing)'}")
    print(f"Meta Desc: {'OK' if report['on_page']['meta_description'] else 'MISSING'}")
    print(f"H1: {report['on_page']['h1'] or '(missing)'}")
    print(f"Images missing alt: {report['on_page']['images_missing_alt']}/{report['on_page']['images_total']}")
    print(f"WhatsApp CTA: {'YES' if report['on_page']['has_whatsapp_cta'] else 'NO'} | tel: {'YES' if report['on_page']['has_tel_link'] else 'NO'}")
    print(f"Sitemap URLs: {report['crawl']['sitemap_url_count']} (HTTP {report['crawl']['sitemap_status']})")
    print(f"JSON-LD types: {', '.join(report['json_ld']['types']) or 'NONE'}")
    print(f"Leaks detected ({len(report['leaks'])}):")
    for leak in report["leaks"]:
        print(f"  - {leak}")
    print("\nSaved full JSON report to: xray_audit_report.json")


if __name__ == "__main__":
    main()
