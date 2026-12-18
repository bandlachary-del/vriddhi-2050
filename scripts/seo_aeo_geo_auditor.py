import json
import re
import ssl
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = []
        self.in_tag = None
        self.h1s = []
        self.headings = []
        self.paragraphs = []
        self.current_text = []
        self.meta_desc = ""
        self.robots_meta = ""
        self.canonical = ""
        self.imgs_total = 0
        self.imgs_with_alt = 0
        self.links_internal = 0
        self.links_external = 0
        self.json_ld_blocks = []
        self._in_json_ld = False
        self._json_ld_buf = []
        self.base_host = ""

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        t = tag.lower()
        if t == "title":
            self.in_title = True
        elif t == "meta":
            name = (attrs_dict.get("name") or "").lower()
            content = attrs_dict.get("content") or ""
            if name == "description":
                self.meta_desc = content.strip()
            elif name == "robots":
                self.robots_meta = content.lower()
        elif t == "link":
            rel = (attrs_dict.get("rel") or "").lower()
            if "canonical" in rel and attrs_dict.get("href"):
                self.canonical = attrs_dict.get("href").strip()
        elif t in ("h1", "h2", "h3", "p"):
            self.in_tag = t
            self.current_text = []
        elif t == "img":
            self.imgs_total += 1
            if (attrs_dict.get("alt") or "").strip():
                self.imgs_with_alt += 1
        elif t == "a":
            href = (attrs_dict.get("href") or "").strip()
            if href and not href.startswith(("#", "mailto:", "tel:", "javascript:")):
                parsed = urllib.parse.urlparse(href)
                if not parsed.netloc or parsed.netloc == self.base_host:
                    self.links_internal += 1
                else:
                    self.links_external += 1
        elif t == "script":
            stype = (attrs_dict.get("type") or "").lower()
            if "application/ld+json" in stype:
                self._in_json_ld = True
                self._json_ld_buf = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t in ("h1", "h2", "h3") and self.in_tag == t:
            txt = re.sub(r"\s+", " ", "".join(self.current_text)).strip()
            if txt:
                self.headings.append((t, txt))
                if t == "h1":
                    self.h1s.append(txt)
            self.in_tag = None
            self.current_text = []
        elif t == "p" and self.in_tag == "p":
            txt = re.sub(r"\s+", " ", "".join(self.current_text)).strip()
            if len(txt.split()) >= 8:
                self.paragraphs.append(txt)
            self.in_tag = None
            self.current_text = []
        elif t == "script" and self._in_json_ld:
            raw_json = "".join(self._json_ld_buf).strip()
            if raw_json:
                self.json_ld_blocks.append(raw_json)
            self._in_json_ld = False
            self._json_ld_buf = []

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        if self._in_json_ld:
            self._json_ld_buf.append(data)
        if self.in_tag in ("h1", "h2", "h3", "p"):
            self.current_text.append(data)


def _ssl_context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def audit_website(url: str) -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urllib.parse.urlparse(url)
    start = time.perf_counter()
    status_code = 0
    html = ""
    fetch_error = ""

    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) VriddhiAuditBot/2.0",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        with urllib.request.urlopen(req, timeout=12, context=_ssl_context()) as resp:
            status_code = getattr(resp, "status", 200)
            html = resp.read().decode("utf-8", errors="replace")
    except Exception as exc:
        fetch_error = str(exc)

    latency_ms = round((time.perf_counter() - start) * 1000, 1)

    if fetch_error and not html:
        return {
            "url": url,
            "reachable": False,
            "error": fetch_error,
            "latency_ms": latency_ms,
            "seo_score": 15,
            "aeo_score": 10,
            "geo_score": 10,
            "overall_score": 12,
            "findings": [f"Site unreachable or blocked ({fetch_error}) — rebuild/deploy fast landing & funnel page."],
            "recommendations": [
                "Deploy fast HTTPS landing page with clear service/admission/booking CTA.",
                "Add Organization/LocalBusiness JSON-LD schema and FAQ blocks.",
            ],
        }

    parser = PageParser()
    parser.base_host = parsed.netloc
    parser.feed(html)

    title_str = re.sub(r"\s+", " ", "".join(parser.title)).strip()
    visible_words = len(re.findall(r"\b\w+\b", re.sub(r"<[^>]+>", " ", html)))
    alt_ratio = (parser.imgs_with_alt / parser.imgs_total) if parser.imgs_total else 1.0

    # --- 1. SEO Score (0-100) ---
    seo = 0
    seo_issues = []
    if url.startswith("https://"):
        seo += 15
    else:
        seo_issues.append("Not served over HTTPS.")
    if 200 <= status_code < 400 and "noindex" not in parser.robots_meta:
        seo += 15
    else:
        seo_issues.append(f"HTTP {status_code} or noindex directive detected.")
    if 20 <= len(title_str) <= 70:
        seo += 15
    else:
        seo_issues.append(f"Title length ({len(title_str)} chars) outside ideal 20-70 char range.")
    if 70 <= len(parser.meta_desc) <= 170:
        seo += 15
    else:
        seo_issues.append("Meta description missing or outside 70-170 char window.")
    if len(parser.h1s) == 1:
        seo += 15
    else:
        seo_issues.append(f"Found {len(parser.h1s)} H1 tags (expected exactly 1 clear H1).")
    if alt_ratio >= 0.8 and visible_words >= 200:
        seo += 15
    else:
        seo_issues.append(f"Thin content ({visible_words} words) or image alt coverage ({int(alt_ratio*100)}%).")
    if latency_ms < 1800 and parser.links_internal >= 2:
        seo += 10
    else:
        seo_issues.append(f"Slow response ({latency_ms}ms) or weak internal linking ({parser.links_internal} links).")

    # --- 2. AEO Score (0-100) ---
    aeo = 0
    aeo_issues = []
    question_headings = [
        h for _, h in parser.headings
        if re.match(r"^(what|who|how|why|when|where|which|can|does|is|are)\b", h.lower()) or "?" in h
    ]
    concise_answer_paras = [p for p in parser.paragraphs if 25 <= len(p.split()) <= 95]
    has_faq_mention = bool(re.search(r"\bfaq\b|frequently asked", html.lower()))

    if question_headings:
        aeo += 35
    else:
        aeo_issues.append("No question-led headings (Who/What/How/Why/Cost) to capture AI Overviews & snippets.")
    if len(concise_answer_paras) >= 2:
        aeo += 35
    else:
        aeo_issues.append("Add concise 40-60 word direct-answer paragraphs immediately beneath key headings.")
    if len(parser.headings) >= 3:
        aeo += 15
    else:
        aeo_issues.append("Expand structured subheadings (H2/H3) for scannable answer extraction.")
    if has_faq_mention:
        aeo += 15
    else:
        aeo_issues.append("Add a visible FAQ section answering top buyer/parent/patient objections.")

    # --- 3. GEO Score (0-100) ---
    geo = 0
    geo_issues = []
    schema_types = []
    for raw in parser.json_ld_blocks:
        try:
            obj = json.loads(raw)
            items = obj if isinstance(obj, list) else [obj]
            for it in items:
                if isinstance(it, dict) and "@type" in it:
                    tval = it["@type"]
                    schema_types.extend(tval if isinstance(tval, list) else [tval])
        except Exception:
            pass

    stats_matches = re.findall(r"(\d+%|\d+\+|\₹\s?\d[\d,]*|AED\s?\d[\d,]*|\$\s?\d[\d,]*|\d+\s*(?:years|clinics|campuses|students|projects))", html, re.I)
    contact_signals = bool(re.search(r"(\+?\d[\d\s\-]{8,}|@[a-z0-9.\-]+\.[a-z]{2,})", html.lower()))

    if schema_types:
        geo += 40
    else:
        geo_issues.append("Missing JSON-LD structured data (add Organization/LocalBusiness/FAQPage schema).")
    if len(stats_matches) >= 2:
        geo += 30
    else:
        geo_issues.append("Add verifiable numbers, pricing/fee/ROI ranges, and concrete proof points for LLM citations.")
    if contact_signals and parser.links_external >= 1:
        geo += 30
    else:
        geo_issues.append("Strengthen verified entity identity (NAP contact details & authoritative reference links).")

    overall = round((seo + aeo + geo) / 3)
    all_findings = seo_issues + aeo_issues + geo_issues
    if not all_findings:
        all_findings = ["Strong baseline across SEO, AEO, and GEO; focus on ongoing content freshness and conversion CRO."]

    return {
        "url": url,
        "reachable": True,
        "status_code": status_code,
        "latency_ms": latency_ms,
        "title": title_str,
        "h1_count": len(parser.h1s),
        "word_count": visible_words,
        "schema_types": sorted(set(schema_types)),
        "question_headings_count": len(question_headings),
        "stat_signals_count": len(stats_matches),
        "seo_score": seo,
        "aeo_score": aeo,
        "geo_score": geo,
        "overall_score": overall,
        "findings": all_findings,
    }


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "https://yuvaedu.org"
    print(json.dumps(audit_website(target), indent=2))
