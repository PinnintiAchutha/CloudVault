"""Measure genuine repository metrics (LOC, file counts, Git commits)."""
from __future__ import annotations

import pathlib
import subprocess

CODE_EXTS = {".py", ".html", ".css", ".js", ".md", ".yml", ".yaml", ".sh", ".conf"}


def main() -> None:
    root = pathlib.Path(__file__).resolve().parent.parent
    total_loc = 0
    by_ext: dict[str, int] = {}
    file_count = 0

    for p in root.rglob("*"):
        if not p.is_file() or p.suffix not in CODE_EXTS or ".git" in p.parts:
            continue
        lines = len(p.read_text(encoding="utf-8", errors="ignore").splitlines())
        total_loc += lines
        by_ext[p.suffix] = by_ext.get(p.suffix, 0) + lines
        file_count += 1

    print(f"Total tracked source/doc files: {file_count}")
    print(f"Total LOC: {total_loc}")
    for ext, count in sorted(by_ext.items(), key=lambda x: x[1], reverse=True):
        print(f"  {ext}: {count}")

    try:
        commits = subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=root, text=True).strip()
        print(f"Git commits on HEAD: {commits}")
    except Exception as exc:
        print(f"Git commit count unavailable: {exc}")


if __name__ == "__main__":
    main()
