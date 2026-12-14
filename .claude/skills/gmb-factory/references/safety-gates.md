# Vriddhi-2050 Pre-Dispatch Safety Gates

1. **SAFE_MODE Enforcement:** `SAFE_MODE=true` is the default state. Any live Evolution API (`:8081`) call requires explicit `approve_live=True`.
2. **Localhost Link Block:** Outbound messages targeting non-sandbox phone numbers are blocked if `preview_url` contains `127.0.0.1`, `localhost`, or `0.0.0.0`.
3. **Recipient Sandbox Gate:** Unless `use_lead_phone=True` is explicitly passed alongside `approve_live=True`, all test messages route strictly to `918121921246`.
4. **Secret Leak Scan:** Outbound payloads and git diffs are scanned for API keys (`sk-`, `Bearer `, raw `apikey` values) before execution.
