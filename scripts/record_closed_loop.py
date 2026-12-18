import json
import sys
from datetime import datetime, timezone
from pathlib import Path

OUT_FILE = Path("data/closed_loop_wins.jsonl")

def record_win(client_name: str, model: str, vertical: str, region: str, outcome: str = "BOOKED_OR_PAID"):
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "client_name": client_name,
        "model": model,
        "vertical": vertical,
        "region": region,
        "outcome": outcome,
    }
    with OUT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    print(json.dumps(entry, indent=2))

if __name__ == "__main__":
    record_win(
        sys.argv[1] if len(sys.argv) > 1 else "Yuva Educational Institutions",
        sys.argv[2] if len(sys.argv) > 2 else "B2C",
        sys.argv[3] if len(sys.argv) > 3 else "Education & EdTech",
        sys.argv[4] if len(sys.argv) > 4 else "India",
        sys.argv[5] if len(sys.argv) > 5 else "BOOKED_OR_PAID",
    )
