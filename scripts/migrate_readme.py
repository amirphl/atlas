#!/usr/bin/env python3
"""Generate the lossless documentation tree from the README at SOURCE_REVISION.

The generated HTML comments are provenance markers used by
scripts/validate_docs_migration.py.  They deliberately keep the rendered
documentation uncluttered while making every migrated source item auditable.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_REVISION = "9e79fd441a526515102861e99a962174a743b5e9"
MANIFEST_PATH = ROOT / "docs" / "migration-manifest.json"

ROOT_GROUPS = [
    ("research", "Research"),
    ("ai", "AI"),
    ("blockchain", "Blockchain"),
    ("security", "Security"),
    ("data", "Data"),
    ("algorithms-and-competitive-programming", "Algorithms & Competitive Programming"),
    ("software-architecture", "Software Architecture"),
    ("career", "Career"),
    ("languages", "Languages"),
    ("engineering-practice", "Engineering Practice"),
    ("learning-library", "Learning Library"),
    ("github-collections", "GitHub Collections"),
    ("web-and-runtime", "Web & Runtime"),
    ("business", "Business"),
    ("people", "People"),
    ("locomotive", "Locomotive"),
    ("vpn", "VPN"),
]

SECTION_PATHS = {
    "Research": ("research",), "AI": ("ai",), "Blockchain": ("blockchain",),
    "Security": ("security",), "Data": ("data",),
    "ACM": ("algorithms-and-competitive-programming",),
    "System Design": ("software-architecture",),
    "Interview": ("career", "interview"), "Linkedin": ("career", "linkedin"),
    "CPP": ("languages", "cpp"), "Golang": ("languages", "golang"),
    "Java, Scala": ("languages", "java-scala"), "Python": ("languages", "python"),
    "Django": ("web-and-runtime", "django"), "Linux": ("engineering-practice", "linux"),
    "DevOps": ("engineering-practice", "devops"), "Cloud": ("engineering-practice", "cloud"),
    "Serialization": ("engineering-practice", "serialization"),
    "Vim": ("engineering-practice", "vim"), "Regex": ("engineering-practice", "regex"),
    "Testing": ("engineering-practice", "testing"),
    "Video Conferencing Stack": ("engineering-practice", "video-conferencing-stack"),
    "Agile": ("engineering-practice", "agile"),
    "Tech Blogs": ("learning-library", "tech-blogs"), "Books": ("learning-library", "books"),
    "Github Awesome": ("github-collections", "awesome"),
    "Github Best Practices": ("github-collections", "best-practices"),
    "Github Tutorials": ("github-collections", "tutorials"),
    "Github Cheatsheets": ("github-collections", "cheatsheets"),
    "Github Checklists": ("github-collections", "checklists"),
    "C": ("languages", "c"), "Rust": ("languages", "rust"),
    "Erlang, Elixir": ("languages", "erlang-elixir"),
    "JavaScript": ("languages", "javascript"), "TypeScript": ("languages", "typescript"),
    "React": ("web-and-runtime", "react"), "Front-End": ("web-and-runtime", "front-end"),
    "Kotlin": ("languages", "kotlin"), "WASM": ("web-and-runtime", "wasm"),
    "HTTP": ("web-and-runtime", "http"), "Startup": ("business", "startup"),
    "Marketing": ("business", "marketing"),
    "Famous CS scientists and engineers": ("people", "famous-cs-scientists-and-engineers"),
    "Locomotive": ("locomotive",), "VPN": ("vpn",),
}


@dataclass
class Item:
    text: str
    line: int
    indent: int
    children: list["Item"] = field(default_factory=list)

    @property
    def content(self) -> str:
        return self.text.lstrip()

    @property
    def is_group(self) -> bool:
        return bool(self.children)


@dataclass
class Section:
    title: str
    line: int
    items: list[Item]


def sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def slug(value: str) -> str:
    value = re.sub(r"\[[^\]]*\]\([^)]*\)", "", value)
    value = re.sub(r"https?://\S+", "", value)
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value or "resources"


def legacy_anchor(title: str) -> str:
    return re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")


def read_source() -> list[str]:
    return subprocess.check_output(
        ["git", "show", f"{SOURCE_REVISION}:README.md"], cwd=ROOT, text=True
    ).splitlines()


def parse_sections(lines: list[str]) -> list[Section]:
    headings = [(index, line[3:]) for index, line in enumerate(lines) if line.startswith("## ")]
    sections: list[Section] = []
    for pos, (start, title) in enumerate(headings):
        end = headings[pos + 1][0] if pos + 1 < len(headings) else len(lines)
        roots: list[Item] = []
        stack: list[Item] = []
        for index in range(start + 1, end):
            line = lines[index]
            match = re.match(r"^( *)([-*+] .*)$", line)
            if not match:
                continue
            indent, content = len(match.group(1)), match.group(2)
            item = Item(content, index + 1, indent)
            while stack and stack[-1].indent >= indent:
                stack.pop()
            if stack:
                stack[-1].children.append(item)
            else:
                roots.append(item)
            stack.append(item)
        sections.append(Section(title, start + 1, roots))
    return sections


def write_readme(path: Path, title: str, source_heading: str | None, source_item: Item | None,
                 children: list[tuple[str, str]], local_items: list[Item], manifest_items: list[dict]) -> None:
    path.mkdir(parents=True, exist_ok=True)
    out = [f"# {title}", ""]
    if source_heading:
        out.extend([f"<!-- source-heading:{sha(source_heading)} -->", ""])
    if source_item:
        out.extend([f"<!-- source-item:{sha(source_item.content)} -->", source_item.content, ""])
        manifest_items.append({"kind": "item", "source_line": source_item.line,
                               "hash": sha(source_item.content), "target": str(path.relative_to(ROOT) / "README.md")})
    if children:
        out.extend(["<!-- navigation:start -->", "## Browse", ""])
        out.extend(f"- [{label}]({target}/README.md)" for label, target in children)
        out.extend(["", "<!-- navigation:end -->", ""])
    if local_items:
        out.extend(["## Resources", ""])
        for item in local_items:
            out.extend([f"<!-- source-item:{sha(item.content)} -->", item.content])
            manifest_items.append({"kind": "item", "source_line": item.line,
                                   "hash": sha(item.content), "target": str(path.relative_to(ROOT) / "README.md")})
        out.append("")
    (path / "README.md").write_text("\n".join(out), encoding="utf-8")


def build_section(section: Section, directory: Path, manifest_items: list[dict], source_item: Item | None = None) -> None:
    groups = [item for item in section.items if item.is_group]
    local = [item for item in section.items if not item.is_group]
    child_specs: list[tuple[str, str]] = []
    used: dict[str, int] = {}
    for item in groups:
        base = slug(item.content[2:])
        used[base] = used.get(base, 0) + 1
        child_slug = base if used[base] == 1 else f"{base}-{used[base]}"
        child_specs.append((item.content[2:], child_slug))
    write_readme(directory, section.title, section.title, source_item, child_specs, local, manifest_items)
    for item, (_, child_slug) in zip(groups, child_specs):
        child_section = Section(item.content[2:], item.line, item.children)
        build_section(child_section, directory / child_slug, manifest_items, item)


def main() -> None:
    lines = read_source()
    sections = parse_sections(lines)
    known = {section.title for section in sections}
    if set(SECTION_PATHS) != known - {"Content"}:
        missing = known - {"Content"} - set(SECTION_PATHS)
        extra = set(SECTION_PATHS) - known
        raise SystemExit(f"section mapping mismatch; missing={missing}, extra={extra}")

    for group, _ in ROOT_GROUPS:
        target = ROOT / group
        if target.exists():
            shutil.rmtree(target)
    shutil.rmtree(ROOT / "docs", ignore_errors=True)

    manifest_items: list[dict] = []
    for group, title in ROOT_GROUPS:
        children = [(section.title, SECTION_PATHS[section.title][-1]) for section in sections
                    if section.title != "Content" and SECTION_PATHS[section.title][0] == group
                    and len(SECTION_PATHS[section.title]) > 1]
        write_readme(ROOT / group, title, None, None, children, [], manifest_items)

    heading_targets = {"Content": "README.md"}
    for section in sections:
        if section.title == "Content":
            continue
        parts = SECTION_PATHS[section.title]
        directory = ROOT.joinpath(*parts)
        build_section(section, directory, manifest_items)
        heading_targets[section.title] = str(directory.relative_to(ROOT) / "README.md")

    root = ["# Reference Collection", "", "A categorized collection of research, engineering, and learning references.", "",
            "<!-- navigation:start -->", "## Browse", ""]
    for group, title in ROOT_GROUPS:
        root.append(f"- [{title}]({group}/README.md)")
    root.extend(["", "<!-- navigation:end -->", "", "## Legacy section links", ""])
    for section in sections:
        anchor = legacy_anchor(section.title)
        target = heading_targets.get(section.title, "README.md")
        root.append(f"<a id=\"{anchor}\"></a>[{section.title}]({target})")
    root.append("")
    (ROOT / "README.md").write_text("\n".join(root), encoding="utf-8")

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "source_revision": SOURCE_REVISION,
        "source_file": "README.md",
        "heading_targets": heading_targets,
        "items": manifest_items,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
