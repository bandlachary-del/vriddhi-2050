from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"apikey[\"'\s:=]+[A-Za-z0-9_-]{12,}", re.IGNORECASE),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}", re.IGNORECASE),
]

LOCAL_HOSTS = ("127.0.0.1", "localhost", "0.0.0.0")
SANDBOX_PHONE = "918121921246"


def validate_dispatch_batch(
    records: list[dict[str, Any]],
    *,
    approve_live: bool = False,
    use_lead_phone: bool = False,
    public_base_url: str = "",
) -> dict[str, Any]:
    """Deterministic safety gate for Vriddhi-2050 outbound GMB preview dispatches."""
    violations: list[str] = []
    warnings: list[str] = []

    env_safe_mode = os.getenv("SAFE_MODE", "true").strip().lower() not in ("0", "false", "no")
    if approve_live and env_safe_mode and os.getenv("VRIDDHI_ALLOW_LIVE_OVERRIDE", "true").lower() != "true":
        violations.append("SAFE_MODE=true is locked by environment; set VRIDDHI_ALLOW_LIVE_OVERRIDE=true to permit live sends.")

    if use_lead_phone and not approve_live:
        violations.append("Blocked: --use-lead-phone cannot be enabled without explicit --approve-live.")

    for idx, rec in enumerate(records, start=1):
        client = rec.get("client_name", f"row-{idx}")
        url = (rec.get("preview_url") or public_base_url or "").strip()
        phone = re.sub(r"\D", "", str(rec.get("recipient_phone") or ""))
        msg = str(rec.get("message") or "")

        if not url:
            violations.append(f"[{client}] Missing preview_url.")
        elif any(host in url for host in LOCAL_HOSTS):
            if approve_live and phone != SANDBOX_PHONE:
                violations.append(
                    f"[{client}] Blocked live send to external phone {phone} with local URL ({url}). Pass --public-base-url first."
                )
            else:
                warnings.append(f"[{client}] Preview URL uses local host ({url}); safe only for local/sandbox review.")

        if approve_live and not use_lead_phone and phone and phone != SANDBOX_PHONE:
            violations.append(
                f"[{client}] Recipient {phone} differs from sandbox {SANDBOX_PHONE} without --use-lead-phone."
            )

        serialized = json.dumps(rec, ensure_ascii=False)
        for pat in SECRET_PATTERNS:
            if pat.search(serialized) or pat.search(msg):
                violations.append(f"[{client}] Potential secret/API key detected in outbound payload.")
                break

    return {
        "allowed": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
        "checked_count": len(records),
    }


def main() -> int:
    # Support both Claude Code PreToolUse JSON on stdin and standalone CLI validation
    stdin_data = ""
    if not sys.stdin.isatty():
        stdin_data = sys.stdin.read().strip()

    if stdin_data:
        try:
            event = json.loads(stdin_data)
            tool_input = json.dumps(event.get("tool_input", {}))
            if "dispatch_gmb_previews.py" in tool_input and "--use-lead-phone" in tool_input and "--approve-live" not in tool_input:
                print("BLOCKED by pre_dispatch_guard: --use-lead-phone requires --approve-live.", file=sys.stderr)
                return 2
            if "dispatch_gmb_previews.py" in tool_input and "--use-lead-phone" in tool_input and "--public-base-url" not in tool_input:
                print("BLOCKED by pre_dispatch_guard: --use-lead-phone requires --public-base-url (non-localhost).", file=sys.stderr)
                return 2
            for pat in SECRET_PATTERNS:
                if pat.search(tool_input):
                    print("BLOCKED by pre_dispatch_guard: secret token detected in tool input.", file=sys.stderr)
                    return 2
        except json.JSONDecodeError:
            pass

    queue_path = Path("reports/gmb_outreach_queue.json")
    if queue_path.exists():
        records = json.loads(queue_path.read_text(encoding="utf-8"))
        res = validate_dispatch_batch(records, approve_live=False, use_lead_phone=False)
        print(json.dumps(res, indent=2))
        return 0 if res["allowed"] else 2

    print(json.dumps({"allowed": True, "violations": [], "warnings": ["No queue file yet."], "checked_count": 0}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
