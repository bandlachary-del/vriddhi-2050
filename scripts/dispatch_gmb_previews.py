from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


def normalize_phone(raw_phone: str, fallback: str = "918121921246") -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    if len(digits) == 10:
        return f"91{digits}"
    return digits if len(digits) >= 11 else fallback


def resolve_public_url(row: dict[str, str], public_base_url: str) -> str:
    raw_full = (row.get("full_preview_url") or "").strip()
    rel_path = (row.get("preview_url") or "").strip()
    if not rel_path and raw_full:
        rel_path = urlparse(raw_full).path

    base = (public_base_url or "").strip().rstrip("/")
    if base:
        if not base.startswith(("http://", "https://")):
            base = f"https://{base}"
        if rel_path:
            return f"{base}/{rel_path.lstrip('/')}"
        return base
    return raw_full or f"http://127.0.0.1:8097/{rel_path.lstrip('/')}"


def build_outreach_message(row: dict[str, str], resolved_url: str) -> str:
    client_name = row.get("client_name", "Team").strip()
    niche = row.get("niche", "local business").strip()
    region = row.get("region", "your area").strip()
    return (
        f"Hi {client_name} team, we noticed your Google Business Profile in {region} "
        f"does not have a conversion landing page linked yet.\n\n"
        f"Our team at Vriddhi built a custom {niche} preview page with instant WhatsApp "
        f"booking and Google/AI search schema for you:\n{resolved_url}\n\n"
        f"Reply YES if you'd like us to connect it to your custom domain and WhatsApp desk."
    )


def post_json(url: str, payload: dict, headers: dict[str, str] | None = None, timeout: int = 20) -> dict:
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=req_headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        return {"status_code": resp.status, "body": raw[:500]}


def main() -> int:
    parser = argparse.ArgumentParser(description="Forward GMB preview URLs to Activepieces (:8080) or Evolution API (:8081).")
    parser.add_argument("--csv", default="reports/gmb_preview_urls.csv", help="Path to gmb_preview_urls.csv")
    parser.add_argument(
        "--public-base-url",
        default=os.getenv("VRIDDHI_PUBLIC_URL", ""),
        help="Public cloudflared tunnel or custom domain base URL (e.g., https://xyz.trycloudflare.com)",
    )
    parser.add_argument("--target", choices=["activepieces", "evolution", "both"], default="activepieces")
    parser.add_argument(
        "--activepieces-webhook",
        default=os.getenv("ACTIVEPIECES_GMB_WEBHOOK", "http://127.0.0.1:8080/api/v1/webhooks/vriddhi-gmb-outreach"),
        help="Activepieces Catch Webhook URL on :8080",
    )
    parser.add_argument(
        "--evolution-url",
        default=os.getenv("EVOLUTION_API_URL", "http://127.0.0.1:8081"),
        help="Evolution API base URL on :8081",
    )
    parser.add_argument(
        "--evolution-instance",
        default=os.getenv("EVOLUTION_INSTANCE", "vriddhi"),
        help="Evolution API instance name",
    )
    parser.add_argument(
        "--evolution-apikey",
        default=os.getenv("EVOLUTION_API_KEY", ""),
        help="Evolution API global/instance apikey header",
    )
    parser.add_argument(
        "--approve-live",
        action="store_true",
        help="Explicitly override SAFE_MODE=true to execute live outbound HTTP/WhatsApp calls",
    )
    parser.add_argument(
        "--use-lead-phone",
        action="store_true",
        help="Send to lead's phone number instead of safe test number 918121921246",
    )
    parser.add_argument(
        "--test-phone",
        default="918121921246",
        help="Safe sandbox WhatsApp recipient when --use-lead-phone is not passed",
    )
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"CSV not found: {csv_path}")
        return 1

    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("No rows found in gmb_preview_urls.csv")
        return 0

    if not args.public_base_url and args.approve_live:
        print("WARNING: --public-base-url not set; outbound links will use 127.0.0.1:8097 (unreachable on mobile).")


    # Pre-dispatch deterministic safety hook
    hooks_dir = Path(__file__).resolve().parent.parent / ".claude" / "hooks"
    if str(hooks_dir) not in sys.path:
        sys.path.insert(0, str(hooks_dir))
    from pre_dispatch_guard import validate_dispatch_batch

    preview_candidates = []
    for row in rows:
        t_phone = (
            normalize_phone(row.get("whatsapp_number", ""), args.test_phone)
            if args.use_lead_phone
            else normalize_phone(args.test_phone, "918121921246")
        )
        p_url = resolve_public_url(row, args.public_base_url)
        preview_candidates.append({
            "client_name": row.get("client_name", ""),
            "preview_url": p_url,
            "recipient_phone": t_phone,
            "message": build_outreach_message(row, p_url),
        })

    guard_result = validate_dispatch_batch(
        preview_candidates,
        approve_live=args.approve_live,
        use_lead_phone=args.use_lead_phone,
        public_base_url=args.public_base_url,
    )
    if not guard_result["allowed"]:
        print("BLOCKED by pre_dispatch_guard:")
        for v in guard_result["violations"]:
            print(f" - {v}")
        return 2

    safe_mode = not args.approve_live
    queue_records: list[dict] = []

    for row in rows:
        target_phone = (
            normalize_phone(row.get("whatsapp_number", ""), args.test_phone)
            if args.use_lead_phone
            else normalize_phone(args.test_phone, "918121921246")
        )
        public_preview_url = resolve_public_url(row, args.public_base_url)
        message_text = build_outreach_message(row, public_preview_url)
        item = {
            "client_name": row.get("client_name", ""),
            "niche": row.get("niche", ""),
            "region": row.get("region", ""),
            "local_preview_url": row.get("full_preview_url", ""),
            "preview_url": public_preview_url,
            "recipient_phone": target_phone,
            "safe_mode": safe_mode,
            "status": "QUEUED_FOR_APPROVAL" if safe_mode else "READY_TO_DISPATCH",
            "message": message_text,
            "queued_at": datetime.now(timezone.utc).isoformat(),
            "dispatch_results": {},
        }

        if args.target in ("activepieces", "both"):
            ap_payload = {
                "source": "vriddhi-2050-batch-gmb",
                "safe_mode": safe_mode,
                "approved": args.approve_live,
                "client_name": item["client_name"],
                "niche": item["niche"],
                "region": item["region"],
                "preview_url": public_preview_url,
                "recipient_phone": target_phone,
                "outreach_message": message_text,
            }
            try:
                item["dispatch_results"]["activepieces"] = post_json(args.activepieces_webhook, ap_payload)
                if not safe_mode:
                    item["status"] = "SENT_TO_ACTIVEPIECES"
            except Exception as exc:
                item["dispatch_results"]["activepieces_error"] = str(exc)

        if args.target in ("evolution", "both"):
            if safe_mode:
                item["dispatch_results"]["evolution"] = {
                    "blocked_by_safe_mode": True,
                    "reason": "Pass --approve-live to send live WhatsApp messages via Evolution API (:8081).",
                }
            else:
                evo_endpoint = f"{args.evolution_url.rstrip('/')}/message/sendText/{args.evolution_instance}"
                evo_headers = {"apikey": args.evolution_apikey} if args.evolution_apikey else {}
                evo_payload = {
                    "number": target_phone,
                    "text": message_text,
                }
                try:
                    item["dispatch_results"]["evolution"] = post_json(evo_endpoint, evo_payload, headers=evo_headers)
                    item["status"] = "SENT_VIA_EVOLUTION"
                except Exception as exc:
                    item["dispatch_results"]["evolution_error"] = str(exc)

        queue_records.append(item)

    queue_path = Path("reports/gmb_outreach_queue.json")
    queue_path.write_text(json.dumps(queue_records, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Processed {len(queue_records)} leads (safe_mode={safe_mode}, target={args.target})")
    print(f"Approval queue log: {queue_path.resolve()}")
    for rec in queue_records:
        print(f" - {rec['client_name']} -> {rec['recipient_phone']} [{rec['status']}] {rec['preview_url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
