import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from urllib.parse import quote_plus, urljoin, urlparse
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

PARTNER_ECOSYSTEM = {
    "Healthcare (Practo / 1mg / Apollo / Lybrate / HexaHealth)": ["practo.com", "1mg.com", "apollo247.com", "lybrate.com", "hexahealth.com"],
    "Hospitality & Tickets (BookMyShow / Yatra / MMT / TripAdvisor)": ["bookmyshow.com", "yatra.com", "makemytrip.com", "travelguru.com", "tripadvisor.", "klook.com"],
    "Real Estate (Bayut / PropertyFinder / 99acres / MagicBricks)": ["bayut.com", "propertyfinder.ae", "99acres.com", "magicbricks.com", "housing.com"],
    "Education (Shiksha / Collegedunia / Careers360)": ["shiksha.com", "collegedunia.com", "careers360.com"],
    "Local Directories & Reviews (Justdial / Sulekha / IndiaMART / Trustpilot)": ["justdial.com", "sulekha.com", "indiamart.com", "trustpilot.com", "glassdoor."],
}

def detect_stack(html: str) -> list:
    low = html.lower()
    sigs = {
        "WordPress": ["wp-content", "wp-includes"],
        "Shopify": ["cdn.shopify.com", "shopify-section"],
        "Next.js / React": ["__next_data__", "_next/static"],
        "Webflow": ["webflow.com", "w-nav"],
        "Google Tag Manager": ["googletagmanager.com/gtm.js"],
        "Google Analytics (GA4)": ["gtag(", "google-analytics.com"],
        "Meta Pixel (FB/IG Ads)": ["connect.facebook.net", "fbq("],
        "Google Ads Conversion": ["googleadservices.com", "aw-"],
        "WhatsApp Widget": ["wa.me", "api.whatsapp.com", "whatsapp"],
        "Razorpay / Stripe Payments": ["razorpay.com", "stripe.com"],
        "Cloudflare": ["cloudflare", "cf-ray"],
    }
    return [name for name, keys in sigs.items() if any(k in low for k in keys)]

def fetch_sitemap_urls(base: str) -> list:
    for path in ["/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml"]:
        try:
            r = requests.get(urljoin(base, path), headers=HEADERS, timeout=10)
            if r.status_code == 200 and "<loc>" in r.text:
                return re.findall(r"<loc>(.*?)</loc>", r.text)
        except Exception:
            pass
    return []

def run_subfinder(domain: str) -> list:
    if not shutil.which("subfinder"):
        return []
    try:
        out = subprocess.check_output(["subfinder", "-d", domain, "-silent"], stderr=subprocess.DEVNULL, timeout=30, text=True)
        return [line.strip() for line in out.splitlines() if line.strip()][:25]
    except Exception:
        return []

def run_xray(url: str):
    if not url.startswith("http"):
        url = "https://" + url
    parsed = urlparse(url)
    domain = parsed.netloc.replace("www.", "")
    brand = domain.split(".")[0].capitalize()
    base = f"{parsed.scheme}://{parsed.netloc}"

    print(f"[1/7] Fetching homepage {url} ...")
    res = requests.get(url, headers=HEADERS, timeout=15)
    html = res.text
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    text_low = text.lower()

    # Core SEO / SXO / GEO / AIO checks
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    md_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = md_tag["content"].strip() if md_tag and md_tag.get("content") else ""
    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    h2s = [h.get_text(" ", strip=True) for h in soup.find_all("h2")]
    imgs = soup.find_all("img")
    imgs_missing_alt = sum(1 for i in imgs if not i.get("alt"))
    canonical = bool(soup.find("link", rel="canonical"))
    og_tags = len(soup.find_all("meta", property=re.compile(r"^og:")))
    has_viewport = bool(soup.find("meta", attrs={"name": "viewport"}))

    ld_blocks = soup.find_all("script", type="application/ld+json")
    ld_text = " ".join((b.string or "").lower() for b in ld_blocks)
    has_faq = "faqpage" in ld_text
    has_local = any(k in ld_text for k in ["localbusiness", "organization", "medicalclinic", "dentist", "educationalorganization"])
    has_rating_schema = "aggregaterating" in ld_text

    links = [a.get("href", "") for a in soup.find_all("a", href=True)]
    has_wa = any("wa.me" in l or "whatsapp" in l.lower() for l in links)
    has_tel = any(l.startswith("tel:") for l in links)
    has_form = len(soup.find_all("form")) > 0

    try:
        has_robots = requests.head(urljoin(base, "/robots.txt"), headers=HEADERS, timeout=6).status_code == 200
    except Exception:
        has_robots = False

    print("[2/7] Detecting tech stack & ad pixels ...")
    stack = detect_stack(html)

    print("[3/7] Scanning outbound partner & directory tie-ups ...")
    ext_domains = sorted({urlparse(l).netloc.replace("www.", "") for l in links if l.startswith("http") and domain not in l})
    detected_partners = []
    for cat, domains in PARTNER_ECOSYSTEM.items():
        hits = [d for d in ext_domains if any(p in d for p in domains)]
        if hits:
            detected_partners.append((cat, hits))

    print("[4/7] Pulling sitemap.xml & robots.txt ...")
    sitemap_urls = fetch_sitemap_urls(base)
    has_sitemap = len(sitemap_urls) > 0
    junk_pages = [u for u in sitemap_urls if any(x in u.lower() for x in ["sample-page", "hello-world", "/test/", "182-2"])]

    print("[5/7] Checking subdomains (subfinder) ...")
    subdomains = run_subfinder(domain)

    print("[6/7] Extracting top keywords & building 2027 scorecard ...")
    words = re.findall(r"\b[a-zA-Z]{4,}\b", text_low)
    stop = {"with", "that", "this", "from", "your", "have", "more", "about", "will", "what", "when", "where", "which", "their", "there", "been", "into", "also", "home", "page", "menu", "contact", "click", "read", "privacy", "policy", "terms"}
    freq = {}
    for w in words:
        if w not in stop:
            freq[w] = freq.get(w, 0) + 1
    top_keywords = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:15]

    seo_score = (15 if title else 0) + (15 if meta_desc else 0) + (15 if h1s else 0) + (10 if has_robots else 0) + (15 if has_sitemap else 0) + (10 if canonical else 0) + max(0, 20 - imgs_missing_alt * 2)
    aeo_score = (40 if has_faq else 0) + (35 if has_local else 0) + (25 if "?" in text_low else 0)
    geo_score = (35 if has_wa else 0) + (25 if has_tel else 0) + (20 if has_form else 0) + (20 if re.search(r"\b\d{6}\b", text_low) else 0)
    overall = round((seo_score + aeo_score + geo_score) / 3)

    leak_tags = []
    if not has_rating_schema:
        leak_tags.append("LEAK-01/04: Missing AggregateRating Schema (No star ratings in search)")
    if not has_wa:
        leak_tags.append("LEAK-SXO: Missing WhatsApp Click-to-Chat (wa.me)")
    if not has_faq or not has_local:
        leak_tags.append("LEAK-AIO: Missing FAQ/LocalBusiness Schema for ChatGPT, Claude, Gemini & Perplexity")
    if junk_pages:
        leak_tags.append(f"LEAK-TECH: {len(junk_pages)} indexed junk/default pages found in sitemap ({', '.join(junk_pages[:3])})")
    leak_tags.append("LEAK-05: Verify GMB Q&A, Services & Weekly Posts")
    leak_tags.append("LEAK-06: Verify Bing Places Local Listing (Powers Copilot & ChatGPT Search)")

    slug = re.sub(r"[^a-zA-Z0-9]+", "_", domain).strip("_")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_md = f"reports/complete_xray_{slug}_{ts}.md"
    out_html = f"reports/complete_pitch_deck_{slug}_{ts}.html"

    q_site = quote_plus(f"site:{domain}")
    q_mentions = quote_plus(f'"{domain}" -site:{domain}')
    q_tieups = quote_plus(f'"{brand}" ("partner" OR "tie-up" OR "MOU" OR "powered by" OR "official partner") -site:{domain}')
    q_bing_places = quote_plus(f'"{brand}" site:bing.com/maps')
    q_ai_prompt = quote_plus(f"What is {brand} ({domain}) known for, what are their reviews, services, and top competitors?")

    print("[7/7] Generating Complete Markdown Report & PDF-Ready Pitch Deck ...")
    rows_html = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in top_keywords[:10])
    partners_html = "".join(f"<li><strong>{cat}:</strong> {', '.join(hits)}</li>" for cat, hits in detected_partners) or "<li>No major aggregator/partner links embedded directly on homepage (use Google Dork below).</li>"
    sub_html = ", ".join(subdomains) if subdomains else "Only primary domain found (opportunity for landing-page/portal subdomains)."

    pitch_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Vriddhi 2050 — Complete A-to-Z Pitch Deck — {domain}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 28px; background: #0b1020; color: #e8eefc; }}
    .deck {{ max-width: 1000px; margin: 0 auto; }}
    .card {{ background: #131b33; border: 1px solid #24325c; border-radius: 14px; padding: 18px 20px; margin-bottom: 16px; page-break-inside: avoid; }}
    .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 16px; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }}
    .kpi {{ background: #0c1326; border: 1px solid #24325c; border-radius: 12px; padding: 14px; text-align: center; }}
    .kpi .v {{ font-size: 28px; font-weight: 800; color: #2dd4bf; margin-top: 4px; }}
    h1 {{ margin: 0 0 4px 0; font-size: 24px; }}
    h2 {{ margin: 0 0 10px 0; font-size: 15px; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.04em; }}
    .muted {{ color: #94a3b8; font-size: 12px; }}
    a {{ color: #60a5fa; text-decoration: none; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
    th, td {{ text-align: left; padding: 7px 9px; border-bottom: 1px solid #24325c; }}
    .btn {{ background: #0d9488; color: #fff; padding: 9px 16px; border-radius: 10px; font-weight: 700; font-size: 13px; border: none; cursor: pointer; }}
    .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; background:rgba(20,184,166,0.16); color:#5eead4; }}
    .bad {{ background:rgba(239,68,68,0.18); color:#fca5a5; }}
    @media print {{
      body {{ background: #fff; color: #111827; padding: 12px; }}
      .card, .kpi {{ background: #fff; border: 1px solid #d1d5db; color: #111827; }}
      .no-print {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div class="deck">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <div>
        <h1>Vriddhi 2050 — Complete A-to-Z Client Strategy &amp; Pitch Deck</h1>
        <div class="muted">Target: <strong>{domain}</strong> · HTTP {res.status_code} · Generated {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
      </div>
      <button class="btn no-print" onclick="window.print()">Print / Save as PDF</button>
    </div>

    <div class="grid-4">
      <div class="kpi"><div class="muted">Overall Readiness</div><div class="v">{overall}/100</div></div>
      <div class="kpi"><div class="muted">SEO Score</div><div class="v" style="color:#60a5fa;">{seo_score}</div></div>
      <div class="kpi"><div class="muted">AEO / AIO Score</div><div class="v">{aeo_score}</div></div>
      <div class="kpi"><div class="muted">GEO / SXO Score</div><div class="v" style="color:#fcd34d;">{geo_score}</div></div>
    </div>

    <div class="card">
      <h2>1. Technical, On-Page, SXO &amp; AIO Audit Findings</h2>
      <table>
        <tr><th>Parameter</th><th>Status</th><th>Details / Pitch Note</th></tr>
        <tr><td>Page Title &amp; Meta Description</td><td><span class="badge {'bad' if not (title and meta_desc) else ''}">{'OK' if (title and meta_desc) else 'MISSING'}</span></td><td>{title[:65] or 'Missing title'}</td></tr>
        <tr><td>H1 / H2 Structure &amp; Images</td><td><span class="badge {'bad' if (not h1s or imgs_missing_alt > 3) else ''}">H1:{len(h1s)} · H2:{len(h2s)}</span></td><td>{len(imgs)} images found · <strong>{imgs_missing_alt} missing ALT tags</strong></td></tr>
        <tr><td>robots.txt &amp; sitemap.xml</td><td><span class="badge {'bad' if not (has_robots and has_sitemap) else ''}">{'OK' if (has_robots and has_sitemap) else 'PARTIAL'}</span></td><td>{len(sitemap_urls)} URLs in sitemap · {len(junk_pages)} junk/default pages</td></tr>
        <tr><td>Mobile Viewport &amp; Canonical / OG</td><td><span class="badge {'bad' if not (has_viewport and canonical) else ''}">OG:{og_tags}</span></td><td>Viewport: {'OK' if has_viewport else 'MISSING'} · Canonical: {'OK' if canonical else 'MISSING'}</td></tr>
        <tr><td>Schema (FAQ / Local / Rating)</td><td><span class="badge {'bad' if not (has_faq and has_local and has_rating_schema) else ''}">{'OK' if (has_faq and has_local and has_rating_schema) else 'INCOMPLETE'}</span></td><td>FAQ: {has_faq} · Local/Org: {has_local} · Rating: {has_rating_schema}</td></tr>
        <tr><td>WhatsApp / Call / Form (SXO)</td><td><span class="badge {'bad' if not has_wa else ''}">{'WA OK' if has_wa else 'WA MISSING'}</span></td><td>WhatsApp: {has_wa} · Click-to-Call: {has_tel} · Form: {has_form}</td></tr>
        <tr><td>Tech Stack &amp; Paid Ad Pixels</td><td><span class="badge">{len(stack)} Detected</span></td><td>{', '.join(stack) if stack else 'None detected'}</td></tr>
        <tr><td>Subdomains (subfinder)</td><td><span class="badge">{len(subdomains)} Found</span></td><td>{sub_html}</td></tr>
      </table>
    </div>

    <div class="card">
      <h2>2. 6-Point Local &amp; Review Leakage Matrix</h2>
      <ul style="margin:0;padding-left:18px;font-size:12px;line-height:1.7;">
        {"".join(f"<li><strong>{t}</strong></li>" for t in leak_tags)}
      </ul>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>3. Top On-Page Target Keywords</h2>
        <table>
          <tr><th>Keyword</th><th>Mentions</th></tr>
          {rows_html}
        </table>
      </div>
      <div class="card">
        <h2>4. Partner Tie-Ups &amp; Live Intelligence</h2>
        <ul style="margin:0 0 10px 0;padding-left:18px;font-size:12px;line-height:1.6;">{partners_html}</ul>
        <div class="muted"><strong>1-Click Deep Checks:</strong></div>
        <ul style="margin:4px 0 0 0;padding-left:18px;font-size:12px;line-height:1.6;">
          <li><a target="_blank" href="https://www.google.com/search?q={q_site}">Google Index Check</a> · <a target="_blank" href="https://www.bing.com/search?q={q_site}">Bing Index</a></li>
          <li><a target="_blank" href="https://www.bing.com/search?q={q_bing_places}">Bing Places Listing</a></li>
          <li><a target="_blank" href="https://www.perplexity.ai/search?q={q_ai_prompt}">Perplexity AI Citation</a> · <a target="_blank" href="https://chatgpt.com/?q={q_ai_prompt}">ChatGPT Search</a></li>
          <li><a target="_blank" href="https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=IN&q={quote_plus(brand)}">Meta Ad Library</a> · <a target="_blank" href="https://adstransparency.google.com/?domain={domain}">Google Ads</a></li>
          <li><a target="_blank" href="https://www.similarweb.com/website/{domain}/">Similarweb Traffic</a> · <a target="_blank" href="https://www.google.com/search?q={q_tieups}">Partner/MOU Dork</a></li>
        </ul>
      </div>
    </div>

    <div class="card">
      <h2>5. 360° Full-Service Execution Plan (Dev · Digital · Sales · Branding · ATL/BTL)</h2>
      <table>
        <tr><th>Function</th><th>Deliverables</th><th>Timeline</th></tr>
        <tr><td><strong>Development &amp; Technical</strong></td><td>Speed/UX fix, XML sitemap, robots.txt, junk page cleanup, JSON-LD schema, WhatsApp &amp; booking setup</td><td>Weeks 1–3</td></tr>
        <tr><td><strong>Marketing (Digital)</strong></td><td>2027 SEO, SXO, GEO, AIO, GMB &amp; Bing Places weekly posting, Meta/Google Ads, Social &amp; YouTube Shorts</td><td>Ongoing (Day 14+)</td></tr>
        <tr><td><strong>Sales &amp; AI Automation</strong></td><td>24/7 AI WhatsApp qualifier, missed-call callback, CRM pipeline, automated review requests &amp; recall</td><td>Weeks 2–4</td></tr>
        <tr><td><strong>Branding, ATL &amp; BTL</strong></td><td>Visual identity, brochures, Print/Radio/OTT (ATL), hoardings/camps/standees/flyers (BTL)</td><td>2–6 Weeks / Campaign</td></tr>
      </table>
    </div>

    <div class="card">
      <h2>6. Worldwide Agency Pricing Benchmarks</h2>
      <table>
        <tr><th>Market</th><th>Currency</th><th>Setup &amp; Audit</th><th>Monthly Retainer</th><th>ATL/BTL Add-On</th><th>Tax</th></tr>
        <tr><td>India</td><td>INR</td><td>15,000 – 45,000</td><td>30,000 – 85,000/mo</td><td>25,000 – 2,50,000+</td><td>+18% GST</td></tr>
        <tr><td>UAE / GCC</td><td>AED</td><td>4,000 – 10,000</td><td>6,500 – 16,000/mo</td><td>5,000 – 35,000+</td><td>+5% VAT</td></tr>
        <tr><td>USA / Canada</td><td>USD</td><td>1,500 – 4,000</td><td>2,500 – 6,500/mo</td><td>2,000 – 15,000+</td><td>0%</td></tr>
        <tr><td>UK / Europe</td><td>GBP</td><td>1,200 – 3,000</td><td>2,000 – 5,000/mo</td><td>1,500 – 12,000+</td><td>+20% VAT</td></tr>
      </table>
    </div>
  </div>
</body>
</html>
"""
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(pitch_html)

    with open(out_md, "w", encoding="utf-8") as f:
        f.write(f"# Vriddhi 2050 Complete X-Ray: {domain}\n\n- Overall: {overall}/100 | SEO: {seo_score} | AEO/AIO: {aeo_score} | GEO/SXO: {geo_score}\n- Sitemap URLs: {len(sitemap_urls)} | Junk Pages: {len(junk_pages)} | Missing Alt: {imgs_missing_alt}\n- Stack: {', '.join(stack) or 'None'}\n- Subdomains: {', '.join(subdomains) or 'Primary only'}\n- PDF Deck: {out_html}\n")

    print(f"\nDONE!\n  Complete PDF Pitch Deck: {out_html}\n  Markdown Summary:        {out_md}\n")

if __name__ == "__main__":
    run_xray(sys.argv[1] if len(sys.argv) > 1 else "https://yuvaedu.org")
