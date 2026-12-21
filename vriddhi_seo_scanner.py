import json
import re
import sys
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Vriddhi2050-SEOScanner/1.0 (+https://zavianglobal.com)"}
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?\(?\d{3,5}\)?[\s-]?\d{3,5}[\s-]?\d{3,5}")
CONTACT_HINTS = ("contact", "about", "reach", "appointment", "book", "location")

def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
    r.raise_for_status()
    return r

def parse_page(url, html):
    soup = BeautifulSoup(html, "html.parser")
    base_domain = urlparse(url).netloc

    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta_desc = ""
    meta_robots = ""
    og_tags = {}
    for m in soup.find_all("meta"):
        name = (m.get("name") or "").lower()
        prop = (m.get("property") or "").lower()
        content = (m.get("content") or "").strip()
        if name == "description":
            meta_desc = content
        elif name == "robots":
            meta_robots = content
        elif prop.startswith("og:"):
            og_tags[prop] = content

    canonical_tag = soup.find("link", rel="canonical")
    canonical = canonical_tag.get("href", "").strip() if canonical_tag else ""

    headings = {
        "h1": [h.get_text(" ", strip=True) for h in soup.find_all("h1")],
        "h2": [h.get_text(" ", strip=True) for h in soup.find_all("h2")],
        "h3": [h.get_text(" ", strip=True) for h in soup.find_all("h3")],
    }

    images = soup.find_all("img")
    images_missing_alt = sum(1 for img in images if not (img.get("alt") or "").strip())

    json_ld = []
    for s in soup.find_all("script", type="application/ld+json"):
        if s.string:
            try:
                json_ld.append(json.loads(s.string))
            except Exception:
                json_ld.append({"parse_error": True})

    internal_links, external_links, contact_candidates = set(), set(), set()
    tel_links, mailto_links, whatsapp_links = set(), set(), set()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("tel:"):
            tel_links.add(href.replace("tel:", "").strip())
            continue
        if href.startswith("mailto:"):
            mailto_links.add(href.replace("mailto:", "").strip())
            continue
        if "wa.me/" in href or "api.whatsapp.com" in href:
            whatsapp_links.add(href)
            continue

        full = urljoin(url, href)
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https"):
            continue
        if parsed.netloc == base_domain:
            internal_links.add(full)
            if any(h in parsed.path.lower() or h in a.get_text(" ", strip=True).lower() for h in CONTACT_HINTS):
                contact_candidates.add(full)
        else:
            external_links.add(full)

    text_content = " ".join(soup.get_text(" ", strip=True).split())
    word_count = len(text_content.split())

    seo_flags = []
    if not title:
        seo_flags.append("MISSING_TITLE")
    elif not (30 <= len(title) <= 65):
        seo_flags.append(f"TITLE_LENGTH_{len(title)}")
    if not meta_desc:
        seo_flags.append("MISSING_META_DESCRIPTION")
    elif not (120 <= len(meta_desc) <= 160):
        seo_flags.append(f"META_DESC_LENGTH_{len(meta_desc)}")
    if len(headings["h1"]) != 1:
        seo_flags.append(f"H1_COUNT_{len(headings['h1'])}")
    if not canonical:
        seo_flags.append("MISSING_CANONICAL")
    if images_missing_alt > 0:
        seo_flags.append(f"IMAGES_MISSING_ALT_{images_missing_alt}")
    if not json_ld:
        seo_flags.append("MISSING_JSON_LD")

    return {
        "url": url,
        "title": title,
        "meta_description": meta_desc,
        "meta_robots": meta_robots,
        "canonical": canonical,
        "og_tags": og_tags,
        "headings": headings,
        "word_count": word_count,
        "content_excerpt": text_content[:1200],
        "images_total": len(images),
        "images_missing_alt": images_missing_alt,
        "json_ld_count": len(json_ld),
        "links": {
            "internal_count": len(internal_links),
            "external_count": len(external_links),
            "contact_candidates": sorted(contact_candidates)[:10],
        },
        "contacts": {
            "tel": sorted(tel_links),
            "mailto": sorted(mailto_links),
            "whatsapp": sorted(whatsapp_links),
            "emails_in_text": sorted(set(EMAIL_RE.findall(text_content)))[:10],
            "phones_in_text": sorted(set(PHONE_RE.findall(text_content)))[:10],
        },
        "seo_flags": seo_flags,
    }

def scan(start_url):
    home_res = fetch(start_url)
    home_data = parse_page(home_res.url, home_res.text)

    contact_pages = []
    for c_url in home_data["links"]["contact_candidates"][:3]:
        try:
            c_res = fetch(c_url)
            contact_pages.append(parse_page(c_res.url, c_res.text))
        except Exception as e:
            contact_pages.append({"url": c_url, "error": str(e)})

    report = {
        "scanned_url": start_url,
        "homepage": home_data,
        "contact_pages": contact_pages,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 vriddhi_seo_scanner.py https://example.com", file=sys.stderr)
        sys.exit(1)
    scan(sys.argv[1])
