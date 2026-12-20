import json, re, sys
import requests
from bs4 import BeautifulSoup

def audit_url(url: str) -> dict:
    if not url.startswith("http"):
        url = "https://" + url
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
    }
    res = requests.get(url, headers=headers, timeout=15)
    soup = BeautifulSoup(res.text, "html.parser")
    text = soup.get_text(" ", strip=True).lower()
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta["content"].strip() if meta and meta.get("content") else ""
    h1s = soup.find_all("h1")
    imgs_missing_alt = sum(1 for i in soup.find_all("img") if not i.get("alt"))
    ld = soup.find_all("script", type="application/ld+json")
    has_faq = any("faqpage" in (b.string or "").lower() for b in ld)
    has_local = any(k in (b.string or "").lower() for b in ld for k in ["localbusiness", "medicalclinic", "dentist", "organization", "educationalorganization"])
    links = [a.get("href", "") for a in soup.find_all("a", href=True)]
    has_wa = any("wa.me" in l or "whatsapp" in l.lower() for l in links)
    has_tel = any(l.startswith("tel:") for l in links)
    has_form = len(soup.find_all("form")) > 0
    return {
        "url": url,
        "status": res.status_code,
        "title": title,
        "scores": {
            "seo": (25 if title else 0) + (25 if meta_desc else 0) + (25 if h1s else 0) + max(0, 25 - imgs_missing_alt * 2),
            "aeo": (40 if has_faq else 0) + (35 if has_local else 0) + (25 if "?" in text else 0),
            "geo": (35 if has_wa else 0) + (25 if has_tel else 0) + (20 if has_form else 0) + (20 if re.search(r"\b\d{6}\b", text) else 0),
        },
        "leakage": {"whatsapp": has_wa, "click_to_call": has_tel, "form": has_form},
    }

if __name__ == "__main__":
    print(json.dumps(audit_url(sys.argv[1] if len(sys.argv) > 1 else "https://yuvaedu.org"), indent=2))
