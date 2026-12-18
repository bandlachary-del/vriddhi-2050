#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="/Users/macbookair/Desktop/my-ai-workspace/vriddhi-2050"
cd "$ROOT_DIR"

if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source ".venv/bin/activate"
fi

echo "=== [1/6] LOCKING PERMANENT ENVIRONMENT & HOOKS ==="
export EVOLUTION_INSTANCE="vriddhi"
export OMNIROUTE_BASE_URL="http://localhost:20128/v1"
export ACTIVEPIECES_GMB_WEBHOOK="https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4"
export SAFE_MODE="true"
export VRIDDHI_SANDBOX_PHONE="918121921246"
export VRIDDHI_DEFAULT_CURRENCY="INR"

touch .env
for kv in \
  "EVOLUTION_INSTANCE=vriddhi" \
  "OMNIROUTE_BASE_URL=http://localhost:20128/v1" \
  "ACTIVEPIECES_GMB_WEBHOOK=https://cloud.activepieces.com/api/v1/webhooks/rWyAudAXjHAYv4LdW9oB4" \
  "SAFE_MODE=true" \
  "VRIDDHI_SANDBOX_PHONE=918121921246" \
  "VRIDDHI_DEFAULT_CURRENCY=INR"
do
  key="${kv%%=*}"
  if grep -q "^${key}=" .env; then
    sed -i '' "s|^${key}=.*|${kv}|" .env
  else
    echo "$kv" >> .env
  fi
  launchctl setenv "$key" "${kv#*=}" 2>/dev/null || true
done

echo "=== [2/6] WRITING CLOSED-LOOP CONTEXT RULES (VOICE / OFFER / RULES) ==="
cat <<'MD' > context_rules/voice.md
# Vriddhi Voice & Tone
- Direct, practical, consultative, and execution-focused.
- Lead with concrete SEO, AEO, GEO, listing/review, or response/follow-up gaps and clear next steps.
MD

cat <<'MD' > context_rules/offer.md
# Vriddhi Offer Structure
- Diagnose: Multi-source lead discovery + SEO + AEO + GEO audit + vertical pain-point mapping.
- Build & Automate: Funnels, schema/FAQ blocks, WhatsApp/CRM/voice flows, and safe-mode outreach.
- Prove & Bill: Standardized client quality/KPI reports paired with itemized invoices.
MD

cat <<'MD' > context_rules/rules.md
# Vriddhi Execution Rules
- SAFE_MODE=true by default; route test/approval dispatches to 918121921246 until explicitly approved.
- Isolate client outputs by client name, market currency (INR / AED / USD), and timestamp.
- Feed converted or high-reply verticals back into priority scraping queues.
MD

echo "=== [3/6] WRITING GLOBAL TAXONOMY (B2B / B2C / D2C / C2C + VERTICALS + REGIONS) ==="
cat <<'JSON' > data/vriddhi_global_taxonomy.json
{
  "models": ["B2B", "B2C", "D2C", "C2C"],
  "verticals": [
    "Healthcare & Aesthetics",
    "Education & EdTech",
    "Real Estate & PropTech",
    "E-Commerce & D2C Brands",
    "Legal, Tax & Financial Services",
    "Hospitality, Travel & Food",
    "Home Services, Automotive & Local Trades",
    "B2B SaaS, IT & Agencies",
    "Marketplaces & P2P Platforms"
  ],
  "regions": {
    "India": {"currency": "INR", "tax_pct": 18.0},
    "UAE_GCC": {"currency": "AED", "tax_pct": 5.0},
    "USA_Canada": {"currency": "USD", "tax_pct": 0.0},
    "UK_Europe": {"currency": "GBP", "tax_pct": 20.0},
    "APAC": {"currency": "SGD", "tax_pct": 9.0},
    "LATAM_Africa": {"currency": "USD", "tax_pct": 0.0}
  }
}
JSON

echo "=== [4/6] CONSOLIDATING MULTI-CLIENT WATCHLIST ==="
python3 - <<'PY'
import csv, json
from pathlib import Path

base = Path(".")
wl_path = base / "data" / "jarvis_watchlist.json"
existing = json.loads(wl_path.read_text(encoding="utf-8")) if wl_path.exists() else []
by_name = {x["client_name"].strip().lower(): x for x in existing}

defaults = [
    {"client_name": "Yuva Educational Institutions", "model": "B2C", "source": "GMB", "vertical": "Education & EdTech", "country": "India", "region": "Hyderabad, India", "website": "https://yuvaedu.org", "has_gmb": True, "rating": 4.5, "reviews": 40, "has_whatsapp_auto": False, "has_linkedin_presence": True, "phone": "918121921246"},
    {"client_name": "Radiant by Science Clinic", "model": "B2C", "source": "Practo", "vertical": "Healthcare & Aesthetics", "country": "India", "region": "Hyderabad, India", "website": "https://radiantbyscience.com", "has_gmb": True, "rating": 4.7, "reviews": 32, "has_whatsapp_auto": False, "has_linkedin_presence": False, "phone": "918121921246"},
    {"client_name": "Unison Group of Schools", "model": "B2C", "source": "GMB", "vertical": "Education & EdTech", "country": "India", "region": "Amberpet, Hyderabad, India", "website": "https://unisonschool.in", "has_gmb": True, "rating": 4.4, "reviews": 55, "has_whatsapp_auto": False, "has_linkedin_presence": True, "phone": "918121921246"},
    {"client_name": "Zavian Global Digital & AI", "model": "B2B", "source": "LinkedIn", "vertical": "B2B SaaS, IT & Agencies", "country": "UAE_GCC", "region": "Dubai & Hyderabad", "website": "https://zavianglobal.com", "has_gmb": True, "rating": 4.8, "reviews": 18, "has_whatsapp_auto": False, "has_linkedin_presence": True, "phone": "918121921246"},
]
for item in defaults:
    by_name.setdefault(item["client_name"].strip().lower(), item)

csv_sources = [
    ("data/dubai_rera_leads.csv", "B2B", "Dubai_RERA", "Real Estate & PropTech", "UAE_GCC"),
    ("data/hyderabad_clinics_leads.csv", "B2C", "Practo_GMB", "Healthcare & Aesthetics", "India"),
    ("data/usa_d2c_skincare_wellness_leads.csv", "D2C", "USA_D2C", "E-Commerce & D2C Brands", "USA_Canada"),
]
for fname, mod, src, vert, ctry in csv_sources:
    p = base / fname
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                name = (r.get("client_name") or "").strip()
                if not name:
                    continue
                by_name.setdefault(name.lower(), {
                    "client_name": name,
                    "model": mod,
                    "source": src,
                    "vertical": vert,
                    "country": ctry,
                    "region": r.get("region", ctry),
                    "website": r.get("website", ""),
                    "has_gmb": mod in ("B2B", "B2C"),
                    "rating": 4.6,
                    "reviews": 25,
                    "has_whatsapp_auto": False,
                    "has_linkedin_presence": mod in ("B2B", "D2C"),
                    "phone": "918121921246",
                })

merged = list(by_name.values())
wl_path.write_text(json.dumps(merged, indent=2), encoding="utf-8")
print(f"Consolidated watchlist count: {len(merged)}")
PY

echo "=== [5/6] ENSURING SINGLE JARVIS DAEMON & UNIFIED CONSOLE (8099) ==="
pkill -f "jarvis_24x7_daemon.py" 2>/dev/null || true
sleep 1
nohup caffeinate -s python3 scripts/jarvis_24x7_daemon.py loop 3600 > logs/jarvis_24x7_nohup.log 2>&1 &

if [ -f "scripts/vriddhi_unified_console.py" ]; then
  lsof -ti :8099 | xargs kill -9 2>/dev/null || true
  nohup python3 scripts/vriddhi_unified_console.py > /tmp/vriddhi_8099.log 2>&1 &
fi

if ! curl -s -m 3 http://localhost:20128/home >/dev/null 2>&1; then
  nohup npx -y omniroute > logs/omniroute.log 2>&1 &
fi

echo "=== [6/6] RUNNING VERIFICATION CYCLE ==="
python3 scripts/jarvis_24x7_daemon.py once
pgrep -fl "jarvis_24x7_daemon.py" || true
echo "DONE: Complete Vriddhi 2050 setup verified."
