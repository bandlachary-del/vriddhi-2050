from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    reports_dir = Path("reports")
    files = sorted(reports_dir.glob("site-*.html"))
    issues: list[str] = []

    for f in files:
        html_text = f.read_text(encoding="utf-8", errors="ignore")
        if len(html_text) < 500:
            issues.append(f"{f.name}: HTML output unusually short ({len(html_text)} bytes)")
        if "application/ld+json" not in html_text:
            issues.append(f"{f.name}: Missing JSON-LD structured data")

    print(json.dumps({"checked_sites": len(files), "passed": len(issues) == 0, "issues": issues}, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
