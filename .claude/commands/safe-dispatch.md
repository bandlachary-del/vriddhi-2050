# /safe-dispatch
Run pre-dispatch safety checks and stage or execute GMB preview outreach:
1. Validate queue and URLs with `python3 .claude/hooks/pre_dispatch_guard.py`.
2. Stage safe-mode queue via `python3 scripts/dispatch_gmb_previews.py --public-base-url "${VRIDDHI_PUBLIC_URL:-}" --target activepieces`.
3. Display `reports/gmb_outreach_queue.json` for human approval before passing `--approve-live`.
