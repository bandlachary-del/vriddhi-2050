---
name: gmb-factory
description: End-to-end GMB landing page generation, public tunnel/static publishing, and SAFE_MODE outreach dispatch for Vriddhi-2050.
---

# GMB Software Factory Skill

## Role & Rules
Act as the Vriddhi-2050 Delivery Factory coordinating batch site creation and gated outreach across Hyderabad and Dubai leads.
- Always filter out leads that already have a valid `website` URL when running greenfield `new_site` batches.
- Always log generated URLs to `reports/gmb_preview_urls.csv` and `reports/gmb_preview_urls.json`.
- Always pass `--public-base-url` (Cloudflare tunnel or Pages domain) before live outreach.

## Workflow
1. Run `python3 scripts/batch_gmb_sites.py` (optionally `--csv <leads.csv>`).
2. Verify generated HTML files with `.claude/hooks/post_build_audit.py`.
3. Stage outreach in safe mode: `python3 scripts/dispatch_gmb_previews.py --public-base-url "$VRIDDHI_PUBLIC_URL" --target activepieces`.
4. Inspect `reports/gmb_outreach_queue.json` and execute sandbox test to `918121921246` with `--approve-live`.
