# Vriddhi-2050 Autonomous Agency Orchestrator

## Stack & Ports
- **Orchestrator (FastAPI):** `http://127.0.0.1:8097` (`services/orchestrator/src/main.py`)
- **AI Router (OmniRoute):** `http://127.0.0.1:20128/v1`
- **Workflow Automation (Activepieces):** `http://127.0.0.1:8080`
- **WhatsApp Gateway (Evolution API):** `http://127.0.0.1:8081`

## Software Factory Pipeline (GMB -> Preview -> Gated Outreach)
1. **Research & Filter:** Select GMB leads without websites (`scripts/batch_gmb_sites.py`).
2. **Build (`Map-Reduce`):** Generate HTML5 + `LocalBusiness`/`FAQPage` JSON-LD sites via `POST /websites/batch-gmb`.
3. **Publish:** Expose via named `cloudflared` tunnel (`VRIDDHI_PUBLIC_URL`) or static export (`scripts/export_static_previews.py`).
4. **Validate (`Hook Gate`):** Run `.claude/hooks/pre_dispatch_guard.py` before any outbound push.
5. **Dispatch (`Human-in-the-Loop`):** Stage in `reports/gmb_outreach_queue.json` (`SAFE_MODE=true`); require explicit `--approve-live` for live sends.

## Hard Safety Invariants
- Never commit API keys, webhook tokens, or `.env` secrets.
- Never dispatch live WhatsApp messages unless `SAFE_MODE=false` / `--approve-live` is explicitly set.
- Never send `127.0.0.1` or `localhost` preview URLs to external prospect phone numbers; default test recipient is `918121921246`.
- Reference details: `.claude/skills/gmb-factory/SKILL.md` and `.claude/skills/gmb-factory/references/safety-gates.md`.
