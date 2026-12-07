"""Deterministic validator for the standalone `clean-room-dual-gate` Agent Skill."""

from __future__ import annotations

import pathlib
import re
import sys


def validate_skill_dir(skill_root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    skill_md = skill_root / "SKILL.md"
    if not skill_md.exists():
        return [f"Missing SKILL.md at {skill_md}"]

    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        errors.append("SKILL.md is missing YAML frontmatter block (`--- ... ---`).")
    else:
        fm = m.group(1)
        if not re.search(r"^name:\s*clean-room-dual-gate\s*$", fm, re.M):
            errors.append("SKILL.md frontmatter must declare `name: clean-room-dual-gate`.")
        if not re.search(r"^description:\s*", fm, re.M):
            errors.append("SKILL.md frontmatter must declare `description:`.")

    # Verify required universal capability tier & dual-mode tokens exist in SKILL.md
    for token in ("T_FAST", "T_BUILDER", "T_FRONTIER", "Usage Mode", "API Mode", "Step 0a"):
        if token not in text:
            errors.append(f"SKILL.md is missing required dual-mode / tier token `{token}`.")
    if not (skill_root / "references" / "mode-usage.md").exists():
        errors.append("Missing required Usage Mode reference pack: references/mode-usage.md")

    md_files = sorted(skill_root.rglob("*.md"))
    for md in md_files:
        content = md.read_text(encoding="utf-8")
        # 1. Verify relative markdown links resolve to existing files
        for _, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", content):
            if target.startswith(("http://", "https://", "file://", "#")):
                continue
            resolved = (md.parent / target.split("#")[0]).resolve()
            if not resolved.exists():
                errors.append(f"Broken relative link in {md.name}: `{target}`")
        # 2. Verify no escaped dollar signs inside inline backticks
        for span in re.findall(r"`([^`]+)`", content):
            if r"\$" in span:
                errors.append(f"Escaped dollar inside backticks in {md.name}: `{span}`")

    return errors


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    skill_dir = repo_root / "skills" / "clean-room-dual-gate"
    errs = validate_skill_dir(skill_dir)
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    files = sorted(p.relative_to(skill_dir).as_posix() for p in skill_dir.rglob("*.md"))
    print(f"SKILL_VALIDATION_PASS: {len(files)} markdown files checked ({', '.join(files)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
