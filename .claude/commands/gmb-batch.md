# /gmb-batch
Batch-generate previewable websites for GMB leads without websites and verify outputs:
1. Check `curl -sf http://127.0.0.1:8097/health` and `curl -sf http://127.0.0.1:20128/v1/models`.
2. Run `python3 scripts/batch_gmb_sites.py $ARGUMENTS`.
3. Run `python3 .claude/hooks/post_build_audit.py` to validate JSON-LD schema and file integrity.
4. Summarize generated preview URLs from `reports/gmb_preview_urls.csv`.
