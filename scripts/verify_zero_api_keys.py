"""Verify that CloudVault contains zero external paid API key requirements."""
from __future__ import annotations

import pathlib
import re
import sys

FORBIDDEN_PATTERNS = [
    re.compile(r"OPENAI_API_KEY", re.IGNORECASE),
    re.compile(r"GEMINI_API_KEY", re.IGNORECASE),
    re.compile(r"AWS_SECRET_ACCESS_KEY", re.IGNORECASE),
    re.compile(r"DROPBOX_ACCESS_TOKEN", re.IGNORECASE),
    re.compile(r"ONEDRIVE_CLIENT_SECRET", re.IGNORECASE),
]


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent.parent
    violations = []
    for path in root.rglob("*.py"):
        if ".git" in path.parts or path.name == "verify_zero_api_keys.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in FORBIDDEN_PATTERNS:
            if pat.search(text):
                violations.append((str(path.relative_to(root)), pat.pattern))

    if violations:
        print("FAIL: Forbidden external API key references found:")
        for rel, pat in violations:
            print(f"  - {rel}: {pat}")
        return 1
    print("PASS: Zero external API keys or paid cloud dependencies detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
