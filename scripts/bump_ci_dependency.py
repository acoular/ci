#!/usr/bin/env python3
"""Update Acoular CI Git-tag pins in every project manifest below a root."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "build", "dist", "node_modules"}
CI_URL = r"https://github\.com/acoular/ci\.git"


def manifests(root: Path) -> list[Path]:
    return [
        path
        for path in root.rglob("pyproject.toml")
        if not any(part in SKIP_DIRS for part in path.relative_to(root).parts)
    ]


def update_manifest(path: Path, package: str, tag: str) -> bool:
    """Point this package's Acoular CI pin to ``tag``, preserving TOML style.

    The pin is always written with ``subdirectory=packages/<package>``. Older tags
    (e.g. ruff-v1.0) had the package at the repository root and were pinned without a
    subdirectory; carrying only the tag over would build the workspace root instead.
    """
    text = path.read_text()
    escaped_package = re.escape(package)
    tag_prefix = re.escape(tag.split("-v", maxsplit=1)[0])
    subdirectory = f"packages/{package}"

    # PEP 508 direct reference: name @ git+https://github.com/acoular/ci.git@<tag>[#subdirectory=...]
    direct = re.compile(
        rf"(?P<head>{escaped_package}\s*@\s*git\+{CI_URL}@){tag_prefix}-v[\w.-]+(?:#subdirectory=[^\s\"';,\]]*)?"
    )
    updated = direct.sub(lambda m: f"{m['head']}{tag}#subdirectory={subdirectory}", text)

    # [tool.uv.sources] inline table: name = { git = "https://github.com/acoular/ci.git", tag = "<tag>", ... }
    source = re.compile(rf'(?P<head>{escaped_package}\s*=\s*)\{{(?P<body>[^}}]*git\s*=\s*"{CI_URL}"[^}}]*)\}}')

    def fix_source(match: re.Match[str]) -> str:
        body = match["body"]
        if not re.search(rf'tag\s*=\s*"{tag_prefix}-v[\w.-]+"', body):
            return match[0]
        body = re.sub(rf'(tag\s*=\s*"){tag_prefix}-v[\w.-]+"', rf'\g<1>{tag}"', body)
        if re.search(r"subdirectory\s*=", body):
            body = re.sub(r'(subdirectory\s*=\s*")[^"]*"', rf'\g<1>{subdirectory}"', body)
        else:
            body = f'{body.rstrip()}, subdirectory = "{subdirectory}" '
        return f"{match['head']}{{{body}}}"

    updated = source.sub(fix_source, updated)
    if updated == text:
        return False
    path.write_text(updated)
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()

    if "-v" not in args.tag:
        parser.error("tag must contain -v")

    changed = [
        path.relative_to(args.root)
        for path in manifests(args.root)
        if update_manifest(path, args.package, args.tag)
    ]
    print("\n".join(map(str, changed)))


if __name__ == "__main__":
    main()
