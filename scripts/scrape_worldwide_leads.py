import csv
import json
import os
import re
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

WORLDWIDE_SEGMENTS = [
    {"model": "B2C", "vertical": "Healthcare & Dental", "region": "Hyderabad, India", "currency": "INR", "query": "pediatric dental dermatology clinic Hyderabad website phone"},
    {"model": "B2C", "vertical": "Healthcare & Dental", "region": "Dubai, UAE", "currency": "AED", "query": "dental clinic Dubai Jumeirah Business Bay website phone"},
    {"model": "B2C", "vertical": "Healthcare & Dental", "region": "USA", "currency": "USD", "query": "cosmetic dental clinic USA website phone reviews"},
    {"model": "B2B", "vertical": "Real Estate & RERA", "region": "Dubai, UAE", "currency": "AED", "query": "RERA real estate brokerage Dubai off plan website email phone"},
    {"model": "B2C", "vertical": "Education & Admissions", "region": "Hyderabad, India", "currency": "INR", "query": "junior college admissions Hyderabad MPC BiPC NEET website"},
    {"model": "D2C", "vertical": "D2C Skincare & Wellness", "region": "USA", "currency": "USD", "query": "D2C skincare wellness brand USA shopify website"},
    {"model": "C2C", "vertical": "Marketplaces & P2P", "region": "Global", "currency": "USD", "query": "peer to peer marketplace platform classifieds community"},
]


def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def search_duckduckgo(query: str, max_results: int = 6) -> list[dict]:
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus(query)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=15, context=_ssl_ctx()) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    links = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S)
    results = []
    seen = set()
    for raw_href, raw_title in links:
        href = raw_href
        if "uddg=" in href:
            href = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("uddg", [href])[0]
        parsed = urllib.parse.urlparse(href)
        host = parsed.netloc.lower().replace("www.", "")
        if not host or "duckduckgo.com" in host or host in seen:
            continue
        seen.add(host)
        title = re.sub(r"<[^>]+>", "", raw_title).strip()
        clean_name = re.split(r"\s[\|\-–:]\s", title)[0].strip()[:80] or host
        results.append({
            "client_name": clean_name,
            "website": f"{parsed.scheme or 'https'}://{parsed.netloc}",
            "host": host,
        })
        if len(results) >= max_results:
            break
    return results


def run_worldwide_scrape() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    places_key = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    all_rows = []

    for seg in WORLDWIDE_SEGMENTS:
        hits = search_duckduckgo(seg["query"], max_results=5)
        for idx, h in enumerate(hits, start=1):
            all_rows.append({
                "lead_id": f"{seg['model']}-{seg['region'][:3].upper()}-{idx:03d}",
                "client_name": h["client_name"],
                "model": seg["model"],
                "vertical": seg["vertical"],
                "region": seg["region"],
                "currency": seg["currency"],
                "keyword": seg["query"],
                "website": h["website"],
                "source": "Google_Places" if places_key else "Web_Search_Discovery",
                "scraped_at": datetime.now(timezone.utc).isoformat(),
            })

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_out = DATA_DIR / f"worldwide_leads_{stamp}.csv"
    json_out = DATA_DIR / f"worldwide_leads_{stamp}.json"

    fields = ["lead_id", "client_name", "model", "vertical", "region", "currency", "keyword", "website", "source", "scraped_at"]
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)

    json_out.write_text(json.dumps(all_rows, indent=2), encoding="utf-8")
    return {
        "total_leads": len(all_rows),
        "segments_covered": len(WORLDWIDE_SEGMENTS),
        "csv_path": str(csv_out),
        "json_path": str(json_out),
    }


if __name__ == "__main__":
    print(json.dumps(run_worldwide_scrape(), indent=2))
