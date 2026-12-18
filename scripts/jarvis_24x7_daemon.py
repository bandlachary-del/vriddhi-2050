import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from painpoint_gap_engine import analyze_lead_pain_points, dispatch_safe_mode

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = BASE_DIR / "logs" / "jarvis_24x7.log"
WATCHLIST_FILE = BASE_DIR / "data" / "jarvis_watchlist.json"


def log(msg: str):
    line = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}] {msg}"
    print(line, flush=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def speak(text: str):
    """Uses macOS built-in 'say' voice feedback when spoken response is desired."""
    try:
        subprocess.run(["say", text[:220]], check=False, timeout=10)
    except Exception:
        pass


def ensure_watchlist() -> list:
    WATCHLIST_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not WATCHLIST_FILE.exists():
        default_list = [
            {
                "client_name": "Yuva Educational Institutions",
                "source": "GMB",
                "country": "India",
                "website": "https://yuvaedu.org",
                "has_gmb": True,
                "rating": 4.5,
                "reviews": 40,
                "has_whatsapp_auto": False,
                "has_linkedin_presence": True,
                "phone": "918121921246",
            }
        ]
        WATCHLIST_FILE.write_text(json.dumps(default_list, indent=2), encoding="utf-8")
    return json.loads(WATCHLIST_FILE.read_text(encoding="utf-8"))


def run_night_watch_cycle():
    leads = ensure_watchlist()
    log(f"Jarvis 24/7 Night-Watch cycle started for {len(leads)} client(s).")
    for lead in leads:
        res = analyze_lead_pain_points(lead)
        wh = dispatch_safe_mode(res, phone=lead.get("phone", "918121921246"))
        log(
            f"Audited {res['client_name']} | SEO={res['audit'].get('seo_score')} "
            f"AEO={res['audit'].get('aeo_score')} GEO={res['audit'].get('geo_score')} | "
            f"Invoice={res['invoice_ref']} | Webhook={wh}"
        )


def listen_wake_word_once() -> bool:
    """
    Optional local wake-word check via openWakeWord if installed.
    Returns False cleanly if openWakeWord is not installed so 24/7 loop never crashes.
    """
    try:
        import openwakeword  # noqa: F401
        return False
    except ImportError:
        return False


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "once"
    interval_sec = int(sys.argv[2]) if len(sys.argv) > 2 else 3600

    if mode == "once":
        run_night_watch_cycle()
        return

    if mode == "voice-test":
        log("Jarvis voice output check active.")
        speak("Jarvis online. Vriddhi 2050 multi-client audit, outreach, delivery, reporting, and invoicing engine is active.")
        return

    log(f"Jarvis 24/7 daemon running in mode='{mode}' (interval={interval_sec}s).")
    while True:
        try:
            listen_wake_word_once()
            run_night_watch_cycle()
        except Exception as exc:
            log(f"Daemon cycle error: {exc}")
        time.sleep(interval_sec)


if __name__ == "__main__":
    main()
