#!/usr/bin/env python3
"""Validate the generated documentation tree against its recorded source README."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "docs" / "migration-manifest.json").read_text(encoding="utf-8"))


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    source = subprocess.check_output(
        ["git", "show", f"{MANIFEST['source_revision']}:{MANIFEST['source_file']}"], cwd=ROOT, text=True
    )
    headings = [line[3:] for line in source.splitlines() if line.startswith("## ")]
    if set(headings) != set(MANIFEST["heading_targets"]):
        fail("manifest does not map every original heading")

    root_readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for heading in headings:
        anchor = re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
        if f'<a id="{anchor}"></a>' not in root_readme:
            fail(f"missing legacy anchor for {heading}")

    files = list(ROOT.rglob("README.md"))
    marker_hashes = []
    for readme in files:
        text = readme.read_text(encoding="utf-8")
        marker_hashes.extend(re.findall(r"<!-- source-item:([0-9a-f]{64}) -->", text))
        for match in re.findall(r"\[[^]]+\]\(([^)]+/README\.md)\)", text):
            target = (readme.parent / match).resolve()
            if not target.is_file():
                fail(f"broken navigation link {readme.relative_to(ROOT)} -> {match}")

    expected = Counter(item["hash"] for item in MANIFEST["items"])
    actual = Counter(marker_hashes)
    if actual != expected:
        fail("source-item markers are missing, duplicated, or unexpected")
    for path in {item["target"] for item in MANIFEST["items"]} | set(MANIFEST["heading_targets"].values()):
        if not (ROOT / path).is_file():
            fail(f"missing mapped README: {path}")
    doc_roots = {ROOT / Path(path).parts[0] for path in MANIFEST["heading_targets"].values()
                 if path != "README.md"}
    for doc_root in doc_roots:
        for directory in [doc_root, *[path for path in doc_root.rglob("*") if path.is_dir()]]:
            if not (directory / "README.md").is_file():
                fail(f"documentation directory lacks README: {directory.relative_to(ROOT)}")
    print(f"OK: {len(headings)} headings and {sum(expected.values())} source items preserved across {len(files)} READMEs")


if __name__ == "__main__":
    main()
