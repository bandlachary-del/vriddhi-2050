import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def compute_lead_score(audit: dict[str, Any], has_website: bool) -> dict[str, Any]:
    """Score a client/lead (0-100) and assign a priority tier and nurture track."""
    seo = int(audit.get("seo_score") or 0)
    aeo = int(audit.get("aeo_score") or 0)
    geo = int(audit.get("geo_score") or 0)
    reachable = bool(audit.get("dns_resolved", True)) and has_website

    gap_points = 0
    if not reachable:
        gap_points += 35
    if seo < 75:
        gap_points += 25
    if aeo < 70:
        gap_points += 15
    if geo < 65:
        gap_points += 15

    score = min(98, 20 + gap_points)
    if score >= 75:
        tier = "High-Intent Priority"
        nurture_track = "Fast-Track Audit + WhatsApp/Voice Call + 7-Day Follow-Up"
    elif score >= 50:
        tier = "Warm Growth Opportunity"
        nurture_track = "Scorecard Pitch + Email/SMS Sequence + 14-Day Nurture"
    else:
        tier = "Baseline Optimization"
        nurture_track = "Monthly SEO/AEO Rank Check + Periodic Check-In"

    return {
        "score": score,
        "tier": tier,
        "stage": "Audited — Ready for Follow-Up",
        "follow_up_status": "Pending Approval (SAFE_MODE)",
        "nurture_track": nurture_track,
    }


def write_client_report(
    reports_dir: Path,
    client_name: str,
    target: str,
    niche: str,
    region: str,
    crm_record: dict[str, Any],
    pain_points: list[dict[str, str]],
    drafts: dict[str, Any],
    ops_summary: dict[str, Any],
    campaign_pack: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Generate a saved Markdown report on disk so a real report artifact always exists."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", f"{client_name}-{target}".lower()).strip("-")[:50] or "client"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{slug}-{ts}.md"
    filepath = reports_dir / filename

    lines = [
        f"# Vriddhi Client Pain-Point & Growth Report: {client_name}",
        f"- **Target:** {target}",
        f"- **Niche / Region:** {niche} | {region}",
        f"- **Audit Scores:** SEO {audit_scores_line}" if False else f"- **Lead Score & Tier:** {crm_record['score']}/100 ({crm_record['tier']})",
        f"- **CRM Stage & Follow-Up:** {crm_record['stage']} | {crm_record['follow_up_status']}",
        f"- **Nurture Track:** {crm_record['nurture_track']}",
        "",
        "## Segregated Pain Points & Automated Fixes",
    ]
    for p in pain_points:
        lines.append(f"- **[{p['channel']}]** {p['pain_point']} -> *{p['automated_fix']}*")

    lines += [
        "",
        "## Outreach Drafts (Approval Required)",
        f"- **WhatsApp / Evolution:** {drafts.get('whatsapp_evolution_payload', {}).get('text', '')}",
        f"- **Email Subject:** {drafts.get('email', {}).get('subject', '')}",
        f"- **SMS:** {drafts.get('sms', '')}",
        f"- **Voice Opener:** {drafts.get('voice_call_opener', '')}",
        "",
        "## MoU, SOP & Reporting Cadence",
    ]
    for m in ops_summary.get("mou_outline", []):
        lines.append(f"- {m}")
    lines.append(f"- **Cadence:** {', '.join(ops_summary.get('reporting_schedule', []))}")


    cp = campaign_pack or {}
    if cp.get("ad_hooks"):
        lines += ["", "## 3 Ad Hooks"]
        for h in cp["ad_hooks"]:
            lines.append(f"- **{h['angle']} — {h['headline']}:** {h['primary_text']} *(CTA: {h['cta']})*")
    if cp.get("seven_day_content_plan"):
        lines += ["", "## 7-Day Social & Reel Hook Plan"]
        for d in cp["seven_day_content_plan"]:
            lines.append(f"- **{d['day']} ({d['format']}):** {d['hook']}")
    if cp.get("inbound_reply_triage"):
        lines += ["", "## Inbound Reply Triage Rules"]
        for r in cp["inbound_reply_triage"]:
            lines.append(f"- **{r['intent']}:** {r['auto_action']}")


    lines += [
        "",
        "## Shared Client Context Brief",
        f"- **Client / Entity:** {crm_record.get('client_name', target)}",
        f"- **Target / Source:** {target}",
        f"- **Niche & Region:** {niche} | {region}",
        f"- **CRM Stage & Tier:** {crm_record.get('stage', 'N/A')} ({crm_record.get('tier', 'N/A')})",
        f"- **Prior AI Memory:** {', '.join(crm_record.get('customer_memory') or []) or 'Initial audit baseline'}",
        f"- **Execution Guardrail:** SAFE_MODE active — approve drafts before external outbound send",
    ]


    if cp.get("funnel_stages"):
        lines += ["", "## Funnel Leakage & Conversion Map"]
        for st in cp["funnel_stages"]:
            lines.append(f"- **{st['stage']} ({st['estimated_rate']}):** Leak — {st['primary_leak']} | Fix — {st['quick_fix']}")

    filepath.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"filename": filename, "path": str(filepath), "url": f"/reports/{filename}"}


def sync_to_google_sheets(webhook_url: str, row_data: dict[str, Any]) -> dict[str, Any]:
    """Send a structured client row to a Google Sheets webhook (Apps Script / Activepieces / n8n)."""
    if not webhook_url:
        return {
            "synced": False,
            "mode": "local_crm_only",
            "reason": "GOOGLE_SHEETS_WEBHOOK_URL not set; saved in local CRM & SQLite",
            "sheet_row_preview": row_data,
        }

    try:
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(row_data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            return {"synced": True, "http_status": resp.status, "sheet_row": row_data}
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return {"synced": False, "error": str(exc), "sheet_row_preview": row_data}
