#!/usr/bin/env python3
"""
Vriddhi 2050 — Deep Sitemap Crawler (Duplicate Title / H1 / Canonical Check)
Reads sitemap.xml, audits up to MAX_PAGES URLs, and saves deep_audit_report.json.
"""
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional

UA = "Vriddhi2050-DeepAudit/2.1 (+https://bandlachary-del.github.io/vriddhi-2050/)"
MAX_PAGES = 30
TIMEOUT = 12


class PageMetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.in_h1 = False
        self.title: List[str] = []
        self.h1: List[str] = []
        self.meta_desc: Optional[str] = None
        self.canonical: Optional[str] = None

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

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False
        elif tag.lower() == "h1":
            self.in_h1 = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title.append(data)
        if self.in_h1:
            self.h1.append(data)


def fetch(url: str) -> Dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
            return {"status": resp.status, "body": resp.read().decode("utf-8", errors="replace")}
    except Exception as e:
        return {"status": None, "body": "", "error": str(e)}


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "https://advancedfocuseyehospital.com"
    if not target.startswith(("http://", "https://")):
        target = "https://" + target
    parsed = urllib.parse.urlparse(target)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    sm = fetch(f"{origin}/sitemap.xml")
    urls = re.findall(r"<loc>(.*?)</loc>", sm["body"], flags=re.IGNORECASE)[:MAX_PAGES]
    if not urls:
        urls = [target]

    pages = []
    for u in urls:
        res = fetch(u)
        p = PageMetaParser()
        if res["body"]:
            p.feed(res["body"])
        pages.append({
            "url": u,
            "status": res["status"],
            "title": " ".join("".join(p.title).split()),
            "h1": " ".join("".join(p.h1).split()),
            "meta_desc": bool(p.meta_desc),
            "canonical": p.canonical,
        })

    dup_titles = [t for t, c in Counter(x["title"] for x in pages if x["title"]).items() if c > 1]
    dup_h1s = [h for h, c in Counter(x["h1"] for x in pages if x["h1"]).items() if c > 1]
    missing_meta = [x["url"] for x in pages if not x["meta_desc"]]
    missing_canon = [x["url"] for x in pages if not x["canonical"]]

    report = {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "target": origin,
        "pages_crawled": len(pages),
        "duplicate_titles": dup_titles,
        "duplicate_h1s": dup_h1s,
        "missing_meta_description": missing_meta,
        "missing_canonical": missing_canon,
        "pages": pages,
    }

    out = Path("audit_out/deep_audit_report.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Crawled: {len(pages)} URLs | Dup Titles: {len(dup_titles)} | Dup H1s: {len(dup_h1s)}")
    print(f"Missing Meta Desc: {len(missing_meta)} | Missing Canonical: {len(missing_canon)}")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
