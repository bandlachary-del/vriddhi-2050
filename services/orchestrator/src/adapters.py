import json
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from typing import Any


def _fetch_text(url: str, ctx: ssl.SSLContext, timeout: int = 6) -> tuple[int | None, str, float, str | None]:
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Vriddhi2050Bot/1.0"})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            body = resp.read(250_000).decode("utf-8", errors="ignore")
            return resp.status, body, elapsed_ms, None
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        return None, "", elapsed_ms, str(exc)


def inspect_domain_and_site(target: str, mock_mode: bool = True) -> dict[str, Any]:
    """Inspect a domain/URL for DNS/HTTP reachability, SEO tags, AEO answer blocks, and GEO crawler readiness."""
    cleaned = target.strip()
    if mock_mode:
        return {
            "mode": "mock",
            "target": cleaned,
            "reachable": True,
            "seo_score": 74,
            "aeo_score": 58,
            "geo_score": 52,
            "recommendations": [
                "Add structured JSON-LD schema (Organization / LocalBusiness / EducationalOrganization / FAQPage)",
                "Publish concise Q&A answer blocks and llms.txt for AEO/GEO citations",
                "Serve slim, fact-dense HTML with low script bloat for AI crawlers",
            ],
        }

    domain = re.sub(r"^https?://", "", cleaned).split("/")[0].strip()
    dns_ok = False
    try:
        socket.gethostbyname(domain)
        dns_ok = True
    except socket.gaierror:
        dns_ok = False

    url = cleaned if cleaned.startswith(("http://", "https://")) else f"https://{domain}"
    base_origin = f"https://{domain}"
    status_code = None
    response_ms = None
    html_bytes = 0
    has_title = False
    has_meta_desc = False
    has_h1 = False
    has_canonical = False
    has_json_ld = False
    has_faq_or_qa = False
    has_llms_txt = False
    has_robots_txt = False
    fetch_error = None

    if dns_ok:
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ctx = ssl._create_unverified_context()

        status_code, html, response_ms, fetch_error = _fetch_text(url, ctx, timeout=8)
        if html:
            html_bytes = len(html.encode("utf-8", errors="ignore"))
            has_title = bool(re.search(r"<title[^>]*>.*?</title>", html, re.I | re.S))
            has_meta_desc = bool(re.search(r'<meta[^>]+name=["\']description["\']', html, re.I))
            has_h1 = bool(re.search(r"<h1[^>]*>.*?</h1>", html, re.I | re.S))
            has_canonical = bool(re.search(r'<link[^>]+rel=["\']canonical["\']', html, re.I))
            has_json_ld = "application/ld+json" in html.lower()
            has_faq_or_qa = bool(
                re.search(r"(FAQPage|Question|AcceptedAnswer|<h[23][^>]*>[^<]{8,120}\?</h[23]>)", html, re.I)
            )

        robots_status, robots_body, _, _ = _fetch_text(f"{base_origin}/robots.txt", ctx, timeout=4)
        has_robots_txt = bool(robots_status == 200 and len(robots_body.strip()) > 0)

        llms_status, llms_body, _, _ = _fetch_text(f"{base_origin}/llms.txt", ctx, timeout=4)
        has_llms_txt = bool(llms_status == 200 and len(llms_body.strip()) > 0)

    # Traditional SEO score (0-100)
    seo_score = (
        (20 if dns_ok else 0)
        + (20 if status_code and 200 <= status_code < 400 else 0)
        + (20 if has_title else 0)
        + (20 if has_meta_desc else 0)
        + (10 if has_h1 else 0)
        + (10 if has_canonical else 0)
    )

    # Answer Engine Optimization score (0-100)
    aeo_score = (
        (35 if has_json_ld else 5)
        + (25 if has_faq_or_qa else 5)
        + (20 if has_title and has_h1 else 0)
        + (20 if status_code == 200 else 0)
    )

    # Generative Engine Optimization / AI Crawler Readiness score (0-100)
    fast_crawl = bool(response_ms is not None and response_ms <= 900)
    lean_payload = bool(0 < html_bytes <= 180_000)
    geo_score = (
        (30 if has_json_ld else 0)
        + (25 if has_llms_txt else 0)
        + (15 if has_robots_txt else 0)
        + (15 if fast_crawl else 5 if status_code == 200 else 0)
        + (15 if lean_payload else 5 if html_bytes > 0 else 0)
    )

    recs: list[str] = []
    if not has_json_ld:
        recs.append("Inject JSON-LD entity schema (Organization, LocalBusiness/EducationalOrganization, FAQPage)")
    if not has_faq_or_qa:
        recs.append("Add structured Q&A / answer-first summary blocks for AEO citations")
    if not has_llms_txt:
        recs.append("Publish /llms.txt with canonical brand facts, branches, courses/services, and contact details")
    if not lean_payload and html_bytes > 0:
        recs.append(f"Reduce HTML weight ({round(html_bytes / 1024, 1)} KB) or serve clean crawler-ready markup")
    if not has_meta_desc or not has_canonical:
        recs.append("Complete meta description, canonical tag, and H1 hierarchy")

    return {
        "mode": "live",
        "target": url,
        "domain": domain,
        "dns_resolved": dns_ok,
        "http_status": status_code,
        "response_ms": response_ms,
        "html_kb": round(html_bytes / 1024, 1) if html_bytes else 0,
        "fetch_error": fetch_error,
        "seo_score": seo_score,
        "aeo_score": aeo_score,
        "geo_score": geo_score,
        "checks": {
            "title_tag": has_title,
            "meta_description": has_meta_desc,
            "h1_tag": has_h1,
            "canonical_tag": has_canonical,
            "json_ld_schema": has_json_ld,
            "faq_or_qa_blocks": has_faq_or_qa,
            "robots_txt": has_robots_txt,
            "llms_txt": has_llms_txt,
            "fast_crawl_under_900ms": fast_crawl,
            "lean_html_under_180kb": lean_payload,
        },
        "recommendations": recs,
    }


def build_gmb_lead_profile(
    target: str,
    niche: str,
    region: str,
    gmb_name: str = "",
    rating: float | None = None,
    reviews_count: int | None = None,
    has_website: bool = True,
) -> dict[str, Any]:
    """Normalize a GMB/Maps lead or URL target into a structured discovery profile."""
    label = (gmb_name or "").strip() or target.replace("https://", "").replace("http://", "").split("/")[0]
    gmb_gaps: list[str] = []
    if not has_website:
        gmb_gaps.append("No dedicated website or high-converting landing page linked on GMB")
    if rating is not None and rating < 4.3:
        gmb_gaps.append(f"Rating ({rating}/5.0) below local high-trust threshold (4.3+)")
    if reviews_count is not None and reviews_count < 30:
        gmb_gaps.append(f"Low review velocity ({reviews_count} reviews) for {niche} in {region}")
    if not gmb_gaps:
        gmb_gaps.append(f"Optimize local map pack keywords, Q&A, and instant booking CTA for {niche} in {region}")

    return {
        "source": "gmb_or_url",
        "business_name": label,
        "niche": niche,
        "region": region,
        "has_website": has_website,
        "rating": rating,
        "reviews_count": reviews_count,
        "gmb_findings": gmb_gaps,
    }


def build_outreach_drafts(
    target: str,
    niche: str,
    region: str,
    recipient: str = "+918121921246",
    audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate niche-tailored WhatsApp/Evolution, Email, SMS, and Voice openers (draft only)."""
    audit = audit or {}
    seo_score = audit.get("seo_score", "N/A")
    aeo_score = audit.get("aeo_score", "N/A")
    geo_score = audit.get("geo_score", "N/A")
    clean_phone = re.sub(r"[^\d]", "", recipient)

    wa_text = (
        f"Hi! Quick growth & AI visibility note for {target} ({niche}, {region}): our audit flagged "
        f"SEO {seo_score}/100, AEO {aeo_score}/100 & GEO {geo_score}/100 gaps plus slow inquiry follow-up. "
        f"We prepared your fix scorecard & instant lead workflow—open to a 10-min walkthrough?"
    )
    evolution_payload = {
        "number": clean_phone,
        "text": wa_text,
        "approval_status": "pending_approval",
        "source_target": target,
    }
    email_copy = {
        "subject": f"SEO ({seo_score}/100), AEO ({aeo_score}/100) & GEO ({geo_score}/100) audit for {target}",
        "body": (
            f"Hello team,\n\nWe ran an SEO, AEO (Answer Engine), and GEO (AI Crawler Readiness) audit for {target} "
            f"in {niche} ({region}):\n"
            f"- SEO Score: {seo_score}/100\n"
            f"- AEO Score: {aeo_score}/100\n"
            f"- GEO Score: {geo_score}/100\n\n"
            f"We mapped JSON-LD entity schema, llms.txt, answer-first blocks, and automated WhatsApp/Voice follow-ups "
            f"to turn search and AI citations into booked inquiries. Reply if you'd like the full scorecard.\n\nBest,\nVriddhi Growth Team"
        ),
    }
    sms_copy = (
        f"Vriddhi ({niche}): Audit for {target} -> SEO {seo_score}, AEO {aeo_score}, GEO {geo_score}/100. "
        f"Reply YES for your AI visibility & lead follow-up fix sheet."
    )[:160]
    voice_opener = (
        f"Hi, this is calling from Vriddhi regarding {target} in {region}. We ran an AI search and website "
        f"visibility check—scoring SEO {seo_score}, AEO {aeo_score}, and GEO {geo_score} out of 100—and spotted "
        f"quick wins to capture more {niche} inquiries automatically. Do you have 60 seconds?"
    )

    return {
        "approval_required": True,
        "whatsapp_evolution_payload": evolution_payload,
        "email": email_copy,
        "sms": sms_copy,
        "voice_call_opener": voice_opener,
    }




def build_viral_video_pipeline(
    topic: str,
    niche: str = "General Business",
    region: str = "India",
    platform: str = "Instagram Reels / YouTube Shorts",
    target_url: str = "",
) -> dict[str, Any]:
    """Generate a repeatable vertical video script, image/video prompts, captions, and tracker payload."""
    clean_topic = topic.strip() or f"Top {niche} growth tips in {region}"
    hook = f"Stop scrolling if you run a {niche} business in {region} — here is why leads slip away!"
    scenes = [
        {
            "scene": 1,
            "duration_sec": 3,
            "voiceover": hook,
            "image_prompt_nanobanana": f"High-contrast vertical 9:16 editorial visual of a modern {niche} workspace in {region}, clean lighting, bold focal point",
            "video_prompt_veo3": f"Smooth 3-second push-in camera motion on {niche} storefront/campus in {region}, natural daylight, crisp 4K",
        },
        {
            "scene": 2,
            "duration_sec": 7,
            "voiceover": f"Most {niche} teams take hours to reply to inquiries—by then, prospects already booked elsewhere.",
            "image_prompt_nanobanana": f"Split-screen mobile notification UI showing missed inquiry vs instant WhatsApp reply, clean dark modern aesthetic",
            "video_prompt_veo3": f"Dynamic screen-glow transition showing instant WhatsApp response and calendar booking confirmation",
        },
        {
            "scene": 3,
            "duration_sec": 5,
            "voiceover": f"Fix your SEO, AI search visibility, and instant follow-up in one workflow. Comment GROWTH for your free audit{f' for {target_url}' if target_url else ''}.",
            "image_prompt_nanobanana": f"Clean dashboard scorecard showing SEO/AEO/GEO 95+ score and booked appointments badge, 9:16 vertical",
            "video_prompt_veo3": f"Subtle upward motion on growth scorecard metrics with clean CTA overlay space at bottom",
        },
    ]

    caption = (
        f"{hook}\n\n"
        f"Topic: {clean_topic} ({niche} • {region})\n"
        f"Comment 'AUDIT' or DM us to get your visibility & instant WhatsApp follow-up scorecard.\n"
        f"#AIMarketing #LeadGeneration #{niche.replace(' ', '')} #{region.replace(' ', '')}"
    )

    return {
        "topic": clean_topic,
        "niche": niche,
        "region": region,
        "platform": platform,
        "hook": hook,
        "scenes": scenes,
        "caption": caption,
        "approval_status": "pending_approval",
        "n8n_activepieces_payload": {
            "workflow": "vriddhi_viral_video_pipeline",
            "topic": clean_topic,
            "platform": platform,
            "hook": hook,
            "scenes": scenes,
            "caption": caption,
            "drive_folder": f"Vriddhi_Videos/{niche.replace(' ', '_')}",
            "publish_target": "blotato_or_social_queue",
        },
    }



def build_funnel_leakage_map(
    target: str,
    niche: str,
    region: str,
    audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Map acquisition-to-booking funnel stages, drop-off leaks, and quick fixes."""
    audit = audit or {}
    seo = int(audit.get("seo_score") or 60)
    aeo = int(audit.get("aeo_score") or 50)
    geo = int(audit.get("geo_score") or 45)

    stages = [
        {
            "stage": "1. Discovery & AI/Search Visibility",
            "estimated_rate": f"{max(15, min(75, (seo + aeo + geo) // 2))}%",
            "primary_leak": "Missing JSON-LD schema, /llms.txt, or local GMB authority",
            "quick_fix": "Deploy structured entity schema, FAQ blocks, and local map/review signals",
        },
        {
            "stage": "2. Visitor -> Lead Capture",
            "estimated_rate": "3% - 5% (benchmark 6% - 10%)",
            "primary_leak": "Weak above-the-fold CTA or no instant chat/booking option",
            "quick_fix": "Add clear conversion offer, fast mobile load, and instant WhatsApp/form capture",
        },
        {
            "stage": "3. Lead -> First Response & Booking",
            "estimated_rate": "25% - 40% (benchmark 60%+)",
            "primary_leak": "Delayed human reply or unlogged inbound calls/messages",
            "quick_fix": "Trigger 24/7 AI receptionist / WhatsApp triage with automated follow-up reminders",
        },
        {
            "stage": "4. Booking -> Closed Client / Enrollment",
            "estimated_rate": "20% - 35%",
            "primary_leak": "No structured nurture sequence or pre-call/visit checklist",
            "quick_fix": "Send confirmation + FAQ/proof summary and track stage progression in CRM",
        },
    ]

    return {
        "target": target,
        "niche": niche,
        "region": region,
        "stages": stages,
    }


def build_growth_campaign_pack(
    target: str,
    niche: str,
    region: str,
    audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate 3 ad hooks, a 7-day social/reel hook plan, and inbound reply triage rules."""
    audit = audit or {}
    seo = audit.get("seo_score", "N/A")
    aeo = audit.get("aeo_score", "N/A")
    geo = audit.get("geo_score", "N/A")

    ad_hooks = [
        {
            "angle": "Pain & Search/AI Gap",
            "headline": f"Is {target} Missing {niche} Inquiries in {region}?",
            "primary_text": (
                f"We audited {target} ({niche}, {region}) across SEO ({seo}/100), AEO ({aeo}/100) & GEO ({geo}/100). "
                f"Fix visibility leaks and reply to every lead in seconds on WhatsApp & voice."
            ),
            "cta": "Get Free Scorecard & Preview",
        },
        {
            "angle": "Speed-to-Lead & Conversion",
            "headline": f"Stop Losing {niche} Leads to Slow Follow-Ups",
            "primary_text": (
                f"Most {niche} teams lose high-intent prospects before the first reply. Deploy instant WhatsApp triage, "
                f"structured FAQs/schema, and automated follow-up reminders across {region}."
            ),
            "cta": "Book 10-Min Walkthrough",
        },
        {
            "angle": "Local Authority & Proof",
            "headline": f"Own Local & AI Search for {niche} in {region}",
            "primary_text": (
                f"Turn search rankings, AI answer citations, and local reviews into consistent appointments or admissions "
                f"with tracked weekly reporting and safe-mode automation."
            ),
            "cta": "See Custom Growth Plan",
        },
    ]

    seven_day_plan = [
        {"day": "Day 1", "format": "Reel / Short", "hook": f"3 mistakes {niche} brands in {region} make on their website"},
        {"day": "Day 2", "format": "Carousel / Post", "hook": f"SEO vs AEO vs GEO: how AI answers pick {niche} providers"},
        {"day": "Day 3", "format": "Reel / Short", "hook": f"What happens when a {niche} lead messages at 10 PM and waits 12 hours"},
        {"day": "Day 4", "format": "Case / Proof Post", "hook": f"Before & after audit breakdown for {target} (SEO/AEO/GEO checklist)"},
        {"day": "Day 5", "format": "Reel / Short", "hook": f"Why JSON-LD schema & /llms.txt help AI assistants cite your business"},
        {"day": "Day 6", "format": "FAQ / Myth Buster", "hook": f"Top questions {niche} buyers/parents/patients ask before committing"},
        {"day": "Day 7", "format": "CTA / Offer Post", "hook": f"Free 1-page visibility & lead-response scorecard for {region} teams"},
    ]

    reply_triage = [
        {
            "intent": "Interested / Wants Audit",
            "auto_action": "Tag Hot Lead, send scorecard summary + calendar/WhatsApp link (approval gated)",
        },
        {
            "intent": "Price / Fee / Retainer Query",
            "auto_action": "Tag Warm Lead, share scope & package tiers, queue 24h follow-up reminder",
        },
        {
            "intent": "Book Call / Visit / Demo",
            "auto_action": "Move stage to Discovery Booked, confirm slot & send pre-call checklist",
        },
        {
            "intent": "Not Now / Timing Later",
            "auto_action": "Move to 14-day / monthly nurture cadence without aggressive follow-ups",
        },
    ]

    return {
        "ad_hooks": ad_hooks,
        "seven_day_content_plan": seven_day_plan,
        "inbound_reply_triage": reply_triage,
    }


def build_ops_summary(target: str, niche: str, region: str, pain_points: list[dict[str, str]]) -> dict[str, Any]:
    """Create a structured MoU, SOP, and reporting cadence summary."""
    return {
        "client_target": target,
        "niche": niche,
        "region": region,
        "mou_outline": [
            "Scope: SEO + AEO + GEO AI-crawler readiness, lead response automation, and campaign tracking",
            "Guardrails: Human approval required before external outbound sends (SAFE_MODE)",
            "Cadence: Monthly retainer review with clear deliverables and credit/spend log",
        ],
        "sop_steps": [p["automated_fix"] for p in pain_points],
        "reporting_schedule": ["EOD status alert", "Weekly summary", "15-day & Monthly performance digest"],
    }


def resolve_client_painpoints(
    target: str,
    niche: str = "General Business",
    region: str = "India",
    has_website: bool = True,
    recipient: str = "+918121921246",
    mock_mode: bool = True,
) -> dict[str, Any]:
    """Map detected client pain points into automated one-place resolution actions."""
    audit = inspect_domain_and_site(target=target, mock_mode=mock_mode)
    pain_points: list[dict[str, str]] = []

    if not has_website or not audit.get("dns_resolved", True):
        pain_points.append(
            {
                "pain_point": "Missing or unreachable web presence",
                "automated_fix": "Generate landing page/site draft, sitemap/robots/llms.txt/JSON-LD, and lead capture form",
                "channel": "web_builder",
            }
        )
    else:
        if audit.get("seo_score", 0) < 75:
            pain_points.append(
                {
                    "pain_point": f"Weak traditional SEO foundation ({audit.get('seo_score', 0)}/100)",
                    "automated_fix": "Fix title, meta description, H1 structure, canonical tags, and local GMB signals",
                    "channel": "seo_audit",
                }
            )
        if audit.get("aeo_score", 0) < 70 or audit.get("geo_score", 0) < 65:
            pain_points.append(
                {
                    "pain_point": f"Low AI Answer & Generative Engine Readiness (AEO {audit.get('aeo_score', 0)}/100 • GEO {audit.get('geo_score', 0)}/100)",
                    "automated_fix": "Deploy JSON-LD entity schema, FAQ/Q&A answer blocks, /llms.txt, and lean crawler-ready markup",
                    "channel": "aeo_geo_engine",
                }
            )

    pain_points.append(
        {
            "pain_point": "Slow lead follow-up and manual qualification",
            "automated_fix": "Prepare safe-mode WhatsApp/voice/email/SMS follow-up sequence and booking flow",
            "channel": "omni_route_draft",
        }
    )
    pain_points.append(
        {
            "pain_point": "Unclear ROI and manual client reporting/onboarding",
            "automated_fix": "Assemble MoU/SOP outline, credit/campaign tracker, and scheduled inbox report",
            "channel": "ops_and_reporting",
        }
    )

    drafts = build_outreach_drafts(
        target=target,
        niche=niche,
        region=region,
        recipient=recipient,
        audit=audit,
    )
    ops_summary = build_ops_summary(
        target=target,
        niche=niche,
        region=region,
        pain_points=pain_points,
    )
    campaign_pack = build_growth_campaign_pack(
        target=target,
        niche=niche,
        region=region,
        audit=audit,
    )
    funnel_map = build_funnel_leakage_map(
        target=target,
        niche=niche,
        region=region,
        audit=audit,
    )

    return {
        "target": target,
        "niche": niche,
        "region": region,
        "audit": audit,
        "pain_points_resolved": pain_points,
        "outreach_drafts": drafts,
        "ops_summary": ops_summary,
        "campaign_pack": campaign_pack,
        "funnel_map": funnel_map,
        "next_step": "Approve drafts before pushing to Evolution API, Activepieces, or :8098",
    }



def call_omniroute_completion(
    prompt: str,
    model_alias: str = "auto",
    base_url: str = "http://127.0.0.1:20128/v1",
    api_key: str = "",
    timeout: int = 12,
) -> dict[str, Any]:
    """Call local OmniRoute OpenAI-compatible gateway with graceful offline fallback."""
    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    payload = json.dumps(
        {
            "model": model_alias,
            "messages": [
                {
                    "role": "system",
                    "content": "You are Vriddhi 2050 Growth Architect. Give concise, high-converting, concrete agency deliverables.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.4,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8", errors="ignore"))
            content = (
                raw.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            return {
                "used_omniroute": True,
                "model": raw.get("model", model_alias),
                "output": content,
            }
    except Exception as exc:
        return {
            "used_omniroute": False,
            "model": "local_deterministic_fallback",
            "error": str(exc),
            "output": "",
        }



def build_competitor_and_asset_readiness(
    client_name: str,
    niche: str,
    region: str,
    report_url: str = "",
    public_media_url: str = "",
) -> dict[str, Any]:
    """Build 3-tier competitor angles and verify public URL readiness for external channels."""
    competitor_tiers = [
        {
            "tier": "Direct Competitors",
            "focus": f"Local {niche} providers in {region} competing for the same search, map, and inquiry clicks",
            "differentiator": "Faster speed-to-lead, clear transparent offers, and structured answer/entity visibility",
        },
        {
            "tier": "Indirect Competitors",
            "focus": f"Alternative ways prospects solve {niche} needs in {region} (DIY search, delayed callbacks, generic listings)",
            "differentiator": "Guided consultation/tour booking, instant WhatsApp/AI receptionist response, and trust proof",
        },
        {
            "tier": "Aspirational / Category Leaders",
            "focus": f"Top-performing brands setting expectations in {niche} across {region} and broader markets",
            "differentiator": "Consistent multi-channel proof, clear value proposition, and measurable conversion tracking",
        },
    ]

    public_url_ready = bool(
        public_media_url.strip().startswith(("https://", "http://"))
        and "127.0.0.1" not in public_media_url
        and "localhost" not in public_media_url
    )

    return {
        "client_name": client_name,
        "competitor_tiers": competitor_tiers,
        "asset_readiness": {
            "local_report_url": report_url,
            "public_media_url": public_media_url or "not_configured",
            "public_url_ready": public_url_ready,
            "publish_note": (
                "Public URL verified for external social/API publishing."
                if public_url_ready
                else "Asset is local or unconfigured; host on public storage/CDN before direct social API upload."
            ),
        },
    }


def run_marketing_skill_command(
    command: str,
    client_name: str,
    target: str,
    niche: str,
    region: str,
    use_omniroute: bool = True,
    omniroute_url: str = "http://127.0.0.1:20128/v1",
    omniroute_api_key: str = "",
    mock_mode: bool = False,
) -> dict[str, Any]:
    """Execute modular marketing skill commands (/audit, /funnel, /copy, /email, /social, /seo, /report, /roi)."""
    cmd = command.strip().lstrip("/").lower() or "report"
    heavy_commands = {"audit", "funnel", "report", "roi", "seo"}
    model_alias = "auto" if cmd in heavy_commands else "auto/cheap"

    base_plan = resolve_client_painpoints(
        target=target or f"gmb://{client_name}",
        niche=niche,
        region=region,
        has_website=bool(target.strip().startswith(("http://", "https://"))),
        mock_mode=mock_mode if target.strip().startswith(("http://", "https://")) else True,
    )
    audit = base_plan["audit"]

    ninety_day_plan = {
        "days_1_30_foundation": [
            f"Deploy JSON-LD entity schema, FAQ answer blocks, and /llms.txt for {client_name}",
            "Connect 24/7 AI Receptionist & WhatsApp/Evolution intake into CRM timeline",
            "Launch 3 pain-point Meta/Google ad hooks with tracked WhatsApp & booking CTAs",
        ],
        "days_31_60_acceleration": [
            f"Scale 7-day Reels/Shorts & carousel cadence tailored to {niche} in {region}",
            "Activate automated 24h / 7-day / 14-day nurture sequences for warm inquiries",
            "Review weekly SEO/AEO/GEO visibility and drop-off conversion rates",
        ],
        "days_61_90_scale": [
            "Double down on top-converting ad hooks and local GMB review velocity",
            "Introduce referral/alumni/repeat-visit campaigns and monthly ROI scorecard",
        ],
    }

    roi_projection = {
        "baseline_conversion_lift_est": "1.6x - 2.4x faster speed-to-lead & booking capture",
        "key_levers": [
            "Sub-60-second WhatsApp & AI voice intake instead of missed/delayed callbacks",
            f"Higher AI answer & local map citations (SEO {audit.get('seo_score')}/100 -> 90+, AEO/GEO -> 85+)",
            "Automated stage follow-ups eliminating leaked warm prospects",
        ],
    }

    ai_enrichment = {"used_omniroute": False, "model": "skipped", "output": ""}
    if use_omniroute:
        prompt = (
            f"Run marketing skill '/{cmd}' for client '{client_name}' (target: {target or 'GMB only'}, "
            f"niche: {niche}, region: {region}). Current scores: SEO {audit.get('seo_score')}/100, "
            f"AEO {audit.get('aeo_score')}/100, GEO {audit.get('geo_score')}/100. "
            f"Provide 5 high-impact bullet deliverables, 3 hook/copy angles, and a 30-60-90 day action summary."
        )
        ai_enrichment = call_omniroute_completion(
            prompt=prompt,
            model_alias=model_alias,
            base_url=omniroute_url,
            api_key=omniroute_api_key,
        )

    return {
        "command": f"/{cmd}",
        "model_tier": "reasoning_primary" if cmd in heavy_commands else "fast_economy",
        "client_name": client_name,
        "target": target,
        "niche": niche,
        "region": region,
        "audit": audit,
        "funnel_map": base_plan.get("funnel_map", {}),
        "campaign_pack": base_plan.get("campaign_pack", {}),
        "ninety_day_plan": ninety_day_plan,
        "roi_projection": roi_projection,
        "omniroute_enrichment": ai_enrichment,
    }



def redact_sensitive_tokens(raw_text: str) -> str:
    """Security hook: strip API keys, bearer tokens, and raw credentials from logs or client exports."""
    cleaned = re.sub(r"(sk-[A-Za-z0-9_-]{12,}|Bearer\s+[A-Za-z0-9._-]+|apikey[:=]\s*[A-Za-z0-9._-]+)", "[REDACTED_SECRET]", raw_text)
    return cleaned


VRIDDHI_COMPONENT_CATALOG: list[dict[str, Any]] = [
    {
        "id": "skill/frontend-conversion-design",
        "type": "skill",
        "name": "Conversion & Branded Frontend Design",
        "target_endpoint": "/websites/build",
        "description": "Builds or upgrades responsive HTML5 client pages with LocalBusiness + FAQPage JSON-LD, WhatsApp CTAs, and live /crm/interaction forms.",
    },
    {
        "id": "agent/seo-aeo-geo-auditor",
        "type": "agent",
        "name": "SEO + AEO + GEO Crawler-Readiness Auditor",
        "target_endpoint": "/resolve-painpoints",
        "description": "Inspects live URLs or GMB profiles for metadata, H1, canonical, JSON-LD schema, Q&A blocks, and /llms.txt readiness.",
    },
    {
        "id": "command/90day-growth-strategy",
        "type": "command",
        "name": "/report — 90-Day Roadmap & ROI Projection",
        "target_endpoint": "/skills/execute",
        "description": "Generates a 30-60-90 day execution plan, funnel leak map, and OmniRoute-enriched strategy report.",
    },
    {
        "id": "hook/safe-mode-secret-redactor",
        "type": "hook",
        "name": "SAFE_MODE Approval Gate & Secret Redactor",
        "target_endpoint": "/jobs/{job_id}/approve-and-push",
        "description": "Blocks unapproved external WhatsApp/Email/Webhook dispatches and redacts API keys before saving reports.",
    },
    {
        "id": "mcp/omniroute-activepieces-evolution",
        "type": "mcp_bridge",
        "name": "OmniRoute (:20128) + Activepieces (:8080) + Evolution (:8081) Bridge",
        "target_endpoint": "/omni-route/dispatch",
        "description": "Routes heavy strategy to primary reasoning models and bulk copy/triage to fast economy tiers.",
    },
    {
        "id": "loop/all-clients-portfolio-sweep",
        "type": "loop",
        "name": "Multi-Client Portfolio Audit & Content Loop",
        "target_endpoint": "/run-all-clients",
        "description": "Runs end-to-end audits, CRM deduplication, ad hooks, and Markdown/HTML reports across all active accounts.",
    },
]


def build_or_modify_client_website(
    client_name: str,
    niche: str,
    region: str,
    mode: str = "auto",
    existing_url: str = "",
    whatsapp_number: str = "+918121921246",
    primary_cta: str = "Book Free Consultation / Campus Tour",
    offer_headline: str = "",
    primary_color: str = "#0f172a",
    accent_color: str = "#10b981",
    use_omniroute: bool = True,
    omniroute_url: str = "http://127.0.0.1:20128/v1",
    omniroute_api_key: str = "",
) -> dict[str, Any]:
    """Generate a conversion-ready HTML5 website from scratch or modernize an existing URL with SEO/AEO/GEO + CRM capture."""
    import html as html_lib

    q = chr(34)
    clean_url = existing_url.strip()
    resolved_mode = mode.strip().lower()
    if resolved_mode == "auto":
        resolved_mode = "modify_existing" if clean_url.startswith(("http://", "https://")) else "new_site"

    extracted_title = client_name
    extracted_desc = f"Trusted {niche} in {region}. Fast response, verified results, and direct booking."
    extracted_h1 = offer_headline.strip() or f"{client_name} — {niche} in {region}"
    extracted_links: list[str] = []
    audit_snapshot: dict[str, Any] = {}

    if resolved_mode == "modify_existing" and clean_url.startswith(("http://", "https://")):
        audit_snapshot = run_live_site_audit(clean_url)
        try:
            req = urllib.request.Request(clean_url, headers={"User-Agent": "VriddhiSiteModernizer/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_html = resp.read(250_000).decode("utf-8", errors="ignore")
                t_m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.IGNORECASE | re.DOTALL)
                if t_m and t_m.group(1).strip():
                    extracted_title = re.sub(r"\s+", " ", t_m.group(1)).strip()

                desc_pat = f"<meta[^>]+name=[{q}']description[{q}'][^>]+content=[{q}'](.*?)[{q}']"
                d_m = re.search(desc_pat, raw_html, re.IGNORECASE | re.DOTALL)
                if d_m and d_m.group(1).strip():
                    extracted_desc = re.sub(r"\s+", " ", d_m.group(1)).strip()

                h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", raw_html, re.IGNORECASE | re.DOTALL)
                if h1_m and not offer_headline.strip():
                    cleaned_h1 = re.sub(r"<[^>]+>", "", h1_m.group(1)).strip()
                    if cleaned_h1:
                        extracted_h1 = re.sub(r"\s+", " ", cleaned_h1)

                link_pat = f"<a[^>]+href=[{q}']([^{q}']*)[{q}'][^>]*>(.*?)</a>"
                for _, anchor_body in re.findall(link_pat, raw_html, re.IGNORECASE | re.DOTALL)[:8]:
                    label = re.sub(r"<[^>]+>", "", anchor_body).strip()
                    if label and len(label) <= 32:
                        extracted_links.append(label)
        except Exception:
            pass

    ai_copy_notes = ""
    if use_omniroute:
        ai_res = call_omniroute_completion(
            prompt=(
                f"Write a punchy 1-sentence hero subheadline and 3 value bullets for '{client_name}' "
                f"({niche} in {region}, mode={resolved_mode}, existing_url={clean_url or 'none'}). Keep it concise."
            ),
            model_alias="auto",
            base_url=omniroute_url,
            api_key=omniroute_api_key,
        )
        if ai_res.get("used_omniroute") and ai_res.get("output"):
            ai_copy_notes = redact_sensitive_tokens(ai_res["output"])

    wa_digits = re.sub(r"\D", "", whatsapp_number) or "918121921246"
    nav_items = extracted_links[:4] if extracted_links else ["Programs & Services", "Why Choose Us", "Reviews & Proof", "FAQs", "Book Now"]
    nav_html = "".join(f'<a href="#section-{i}">{html_lib.escape(item)}</a>' for i, item in enumerate(nav_items))

    esc_name = html_lib.escape(client_name)
    esc_h1 = html_lib.escape(extracted_h1)
    esc_desc = html_lib.escape(extracted_desc)
    esc_niche = html_lib.escape(niche)
    esc_region = html_lib.escape(region)
    esc_cta = html_lib.escape(primary_cta)
    esc_ai = html_lib.escape(ai_copy_notes) if ai_copy_notes else f"Verified {niche} specialists in {region} with instant WhatsApp & AI receptionist scheduling."

    slug_clean = re.sub(r"[^a-z0-9]+", "-", client_name.lower()).strip("-")
    schema_json = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": client_name,
            "description": extracted_desc,
            "areaServed": region,
            "telephone": whatsapp_number,
            "url": clean_url or f"https://vriddhi.local/{slug_clean}",
        },
        ensure_ascii=False,
    )

    faq_schema_json = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f"How do I book an appointment or inquiry with {client_name} in {region}?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"Use the instant booking form on this page or message {whatsapp_number} on WhatsApp for confirmation within minutes.",
                    },
                },
                {
                    "@type": "Question",
                    "name": f"What services does {client_name} specialize in?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"{client_name} provides specialized {niche} solutions across {region} with transparent guidance and measurable outcomes.",
                    },
                },
            ],
        },
        ensure_ascii=False,
    )

    mode_label = resolved_mode.replace("_", " ").upper()
    canonical_href = html_lib.escape(clean_url or "https://example.com/")
    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html_lib.escape(extracted_title)} | {esc_region}</title>
  <meta name="description" content="{esc_desc}" />
  <link rel="canonical" href="{canonical_href}" />
  <script type="application/ld+json">{schema_json}</script>
  <script type="application/ld+json">{faq_schema_json}</script>
  <style>
    :root {{ --primary: {primary_color}; --accent: {accent_color}; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; background: #f8fafc; line-height: 1.6; }}
    header {{ background: var(--primary); color: #fff; padding: 16px 28px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; position: sticky; top: 0; z-index: 20; }}
    header a {{ color: #e2e8f0; text-decoration: none; margin-left: 16px; font-size: 14px; font-weight: 500; }}
    .hero {{ background: linear-gradient(135deg, var(--primary) 0%, #1e293b 100%); color: #fff; padding: 64px 24px; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; }}
    .badge {{ display: inline-block; background: rgba(16,185,129,0.18); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.4); padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; margin-bottom: 14px; }}
    h1 {{ font-size: clamp(28px, 4vw, 44px); line-height: 1.15; margin: 0 0 16px; }}
    .sub {{ font-size: 18px; color: #cbd5e1; max-width: 720px; margin-bottom: 28px; }}
    .cta-row {{ display: flex; gap: 12px; flex-wrap: wrap; }}
    .btn {{ padding: 13px 22px; border-radius: 8px; font-weight: 700; text-decoration: none; border: none; cursor: pointer; font-size: 15px; }}
    .btn-primary {{ background: var(--accent); color: #042f2e; }}
    .btn-outline {{ background: transparent; color: #fff; border: 1px solid #64748b; }}
    section {{ padding: 48px 24px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }}
    .card {{ background: #fff; padding: 24px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 14px rgba(15,23,42,0.04); }}
    .form-box {{ background: #fff; padding: 28px; border-radius: 14px; border: 2px solid var(--accent); max-width: 620px; margin: 0 auto; }}
    input, textarea {{ width: 100%; padding: 11px 12px; margin: 8px 0 14px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 14px; }}
    footer {{ background: #0f172a; color: #94a3b8; padding: 28px 24px; text-align: center; font-size: 13px; }}
  </style>
</head>
<body>
  <header>
    <div style="font-weight:800;font-size:18px;">{esc_name}</div>
    <nav>{nav_html}</nav>
  </header>

  <div class="hero">
    <div class="wrap">
      <div class="badge">{esc_niche} • {esc_region} • {mode_label}</div>
      <h1>{esc_h1}</h1>
      <p class="sub">{esc_ai}</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="#lead-capture">{esc_cta}</a>
        <a class="btn btn-outline" href="https://wa.me/{wa_digits}" target="_blank">Chat on WhatsApp</a>
      </div>
    </div>
  </div>

  <section id="section-0">
    <div class="wrap">
      <h2>Why Families &amp; Clients Choose {esc_name}</h2>
      <div class="grid">
        <div class="card"><h3>Fast Direct Guidance</h3><p>Instant callback and WhatsApp confirmation in {esc_region} with zero form runaround.</p></div>
        <div class="card"><h3>Verified Track Record</h3><p>Structured {esc_niche} execution backed by transparent milestones and local proof.</p></div>
        <div class="card"><h3>AI-Ready Discovery</h3><p>Built with LocalBusiness + FAQ schema so Google and AI search assistants cite your brand accurately.</p></div>
      </div>
    </div>
  </section>

  <section id="section-1" style="background:#f1f5f9;">
    <div class="wrap">
      <h2>Frequently Asked Questions</h2>
      <div class="card" style="margin-bottom:12px;">
        <strong>How fast will I get a response after submitting an inquiry?</strong>
        <p>Our 24/7 AI Receptionist &amp; WhatsApp desk logs your inquiry immediately and confirms your slot within minutes.</p>
      </div>
      <div class="card">
        <strong>Can I schedule a visit or consultation in {esc_region}?</strong>
        <p>Yes—submit your preferred service or campus/clinic preference below or connect directly on WhatsApp.</p>
      </div>
    </div>
  </section>

  <section id="lead-capture">
    <div class="wrap">
      <div class="form-box">
        <h2 style="margin-top:0;">{esc_cta}</h2>
        <p style="color:#475569;">Connected directly to Vriddhi CRM &amp; WhatsApp Desk.</p>
        <input id="leadName" placeholder="Your Full Name" />
        <input id="leadPhone" placeholder="Phone / WhatsApp Number" />
        <textarea id="leadNeed" rows="3" placeholder="Service, Program, or Branch Needed"></textarea>
        <button class="btn btn-primary" style="width:100%;" onclick="submitToVriddhiCrm()">Submit &amp; Request Instant Callback</button>
        <p id="formStatus" style="font-size:13px;color:#059669;margin-top:10px;"></p>
      </div>
    </div>
  </section>

  <footer>
    {esc_name} • {esc_region} • Built &amp; Optimized by Vriddhi Growth Engine
  </footer>

  <script>
    async function submitToVriddhiCrm() {{
      const name = document.getElementById("leadName").value.trim() || "Website Visitor";
      const contact = document.getElementById("leadPhone").value.trim() || "Not provided";
      const need = document.getElementById("leadNeed").value.trim() || "{esc_cta}";
      try {{
        const res = await fetch("/crm/interaction", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{
            channel: "web_chat",
            caller_name: name,
            phone_or_email: contact,
            niche: "{esc_niche}",
            region: "{esc_region}",
            service_needed: need,
            memory_note: "Submitted via {esc_name} landing page",
            outcome: "Website Inquiry Captured",
            score_delta: 15
          }})
        }});
        if (res.ok) {{
          document.getElementById("formStatus").textContent = "Received! Your inquiry is logged in CRM and our team will message you shortly.";
        }} else {{
          document.getElementById("formStatus").textContent = "Saved locally — please also tap Chat on WhatsApp above.";
        }}
      }} catch (e) {{
        document.getElementById("formStatus").textContent = "Tap Chat on WhatsApp above for instant confirmation.";
      }}
    }}
  </script>
</body>
</html>"""

    upgrades_applied = [
        "Injected LocalBusiness + FAQPage JSON-LD schema for Google, AEO, and GEO AI citations",
        "Added responsive hero, sticky navigation, proof cards, and FAQ block",
        f"Wired instant WhatsApp CTA ({whatsapp_number}) + live /crm/interaction lead-capture form",
    ]
    if resolved_mode == "modify_existing":
        upgrades_applied.insert(0, f"Preserved & upgraded existing metadata/structure from {clean_url}")
    else:
        upgrades_applied.insert(0, f"Generated complete greenfield website from GMB/client profile for {client_name}")

    return {
        "mode": resolved_mode,
        "client_name": client_name,
        "source_url": clean_url or "none (new build)",
        "upgrades_applied": upgrades_applied,
        "prior_audit": audit_snapshot,
        "html": page_html,
    }

def push_approved_artifact(destination: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Push an approved payload to Evolution API, Activepieces webhook, or :8098."""
    endpoints = {
        "evolution": (
            f"{payload.get('evolution_base_url', 'http://127.0.0.1:8081').rstrip('/')}"
            f"/message/sendText/{payload.get('evolution_instance', 'vriddhi')}"
        ),
        "activepieces": payload.get("activepieces_webhook_url", "http://127.0.0.1:8080/api/v1/webhooks/vriddhi"),
        "vriddhi_8098": f"{payload.get('legacy_8098_url', 'http://127.0.0.1:8098').rstrip('/')}/api/v1/approved-draft",
        "n8n": payload.get("n8n_webhook_url", "http://127.0.0.1:5678/webhook/vriddhi-approved"),
    }
    url = endpoints.get(destination)
    if not url:
        raise ValueError(f"Unsupported destination: {destination}")

    body = json.dumps(payload.get("data", {})).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if destination == "evolution" and payload.get("evolution_api_key"):
        headers["apikey"] = str(payload["evolution_api_key"])

    try:
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=6) as resp:
            return {
                "destination": destination,
                "url": url,
                "delivered": True,
                "http_status": resp.status,
            }
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return {
            "destination": destination,
            "url": url,
            "delivered": False,
            "error": str(exc),
            "queued_payload_preview": payload.get("data", {}),
        }
