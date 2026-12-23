#!/usr/bin/env python3
"""
ALCF Agent Skills Registry Builder

Walks the repository tree, parses YAML frontmatter from skill .md files,
validates required fields, detects stale skills, and generates:
  - skills.yaml  (machine-readable registry)
  - INDEX.md     (human-readable index with tables per category)

Dependencies: Python standard library only.

Usage:
    python scripts/build_registry.py [--root PATH] [--warn-stale-days N]
"""

import argparse
import re
import sys
from datetime import datetime, date, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VALID_CATEGORIES = sorted([
    "agents",
    "ai-tools",
    "containers",
    "iri",
    "jobs",
    "networking",
    "software",
    "storage",
    "systems",
])

VALID_SYSTEMS = {"aurora", "polaris", "crux", "all"}

REQUIRED_FIELDS = ["title", "category", "systems", "tags", "description", "last_verified"]
REQUIRED_SECTIONS = ("Purpose", "Prerequisites", "Key Facts", "Examples", "Common Pitfalls", "See Also")
TAG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

SKIP_DIRS = {"scripts", ".github", ".git", "docs", "__pycache__"}
SKIP_FILES = {"README.md", "CONTRIBUTING.md", "SKILL_TEMPLATE.md", "DESIGN_PLAN.md", "INDEX.md"}


class ValidationError(ValueError):
    """Raised when a skill cannot be included in a trustworthy registry."""

# ---------------------------------------------------------------------------
# Frontmatter parsing (stdlib only — no PyYAML)
# ---------------------------------------------------------------------------


def extract_frontmatter(text: str) -> str | None:
    """Return the raw YAML frontmatter string, or None if absent."""
    if not text.startswith("---"):
        return None
    # Find the closing '---' delimiter (must be on its own line after the first)
    end = text.find("\n---", 3)
    if end == -1:
        return None
    return text[3:end].strip()


def _parse_inline_list(value: str) -> list[str]:
    """Parse '[a, b, c]' into ['a', 'b', 'c']."""
    inner = value.strip().strip("[]")
    if not inner:
        return []
    return [item.strip().strip("'\"") for item in inner.split(",") if item.strip()]


def parse_frontmatter(raw: str) -> dict:
    """Parse a raw YAML frontmatter string into a dict.

    Handles:
    - Simple key: value pairs
    - Multiline scalars with > or |
    - List fields with '- item' syntax
    - Inline list fields with '[item1, item2]' syntax
    - Quoted and unquoted values
    - Comment lines starting with #
    """
    result: dict = {}
    lines = raw.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]

        # Skip blank lines and comment-only lines
        if not line.strip() or line.strip().startswith("#"):
            i += 1
            continue

        # Match a top-level key
        m = re.match(r"^(\w[\w-]*)\s*:\s*(.*)", line)
        if not m:
            i += 1
            continue

        key = m.group(1)
        rest = m.group(2).strip()

        # Remove trailing inline comments (only outside quotes)
        # Simple heuristic: if rest doesn't start with a quote, strip from first #
        if rest and not rest.startswith('"') and not rest.startswith("'"):
            comment_match = re.match(r"^(.*?)\s+#.*$", rest)
            if comment_match:
                rest = comment_match.group(1).strip()

        # Case 1: inline list  e.g.  systems: [aurora, polaris]
        if rest.startswith("["):
            result[key] = _parse_inline_list(rest)
            i += 1
            continue

        # Case 2: multiline scalar ( > or | )
        if rest in (">", "|"):
            block_lines = []
            i += 1
            while i < len(lines):
                bline = lines[i]
                # Continuation: indented lines
                if bline and (bline[0] == " " or bline[0] == "\t"):
                    block_lines.append(bline.strip())
                    i += 1
                elif bline.strip() == "":
                    # blank line inside block scalar
                    block_lines.append("")
                    i += 1
                else:
                    break
            result[key] = " ".join(l for l in block_lines if l).strip()
            continue

        # Case 3: value is empty — might be a list on subsequent lines
        if rest == "":
            # Peek ahead for list items
            items = []
            i += 1
            while i < len(lines):
                nline = lines[i]
                lm = re.match(r"^\s+-\s+(.*)", nline)
                if lm:
                    val = lm.group(1).strip().strip("'\"")
                    # Strip trailing comment
                    comment_match2 = re.match(r"^(.*?)\s+#.*$", val)
                    if comment_match2:
                        val = comment_match2.group(1).strip()
                    items.append(val)
                    i += 1
                elif nline.strip() == "" or nline.strip().startswith("#"):
                    i += 1
                else:
                    break
            if items:
                result[key] = items
            else:
                result[key] = ""
            continue

        # Case 4: simple scalar value
        val = rest.strip("'\"")
        result[key] = val
        i += 1

    return result


# ---------------------------------------------------------------------------
# Skill discovery and validation
# ---------------------------------------------------------------------------


def strip_fenced_code(text: str) -> str:
    """Remove fenced examples before validating document structure and links."""
    lines = []
    fence = None
    for line in text.splitlines():
        match = re.match(r"^[ ]{0,3}(`{3,}|~{3,})", line)
        if fence is None:
            if match:
                marker = match.group(1)
                fence = (marker[0], len(marker))
                continue
            lines.append(line)
            continue

        char, minimum_length = fence
        if re.match(rf"^[ ]{{0,3}}{re.escape(char)}{{{minimum_length},}}[ \t]*$", line):
            fence = None
    return "\n".join(lines)


def validate_skill_links(root: Path, md_file: Path, text: str) -> None:
    """Reject relative Markdown/code references that do not resolve in the repo."""
    root = root.resolve()
    targets = [(match.group(1).strip(), False) for match in re.finditer(r"(?<!!)\[[^\]]*\]\(([^)]*)\)", text)]
    for match in re.finditer(r"`([^`\n]+)`", text):
        value = match.group(1).strip()
        if value.endswith(".md") or (value.endswith("/") and value.startswith(("./", "../"))):
            targets.append((value, True))

    broken = []
    for raw_target, allow_root_fallback in targets:
        if not raw_target:
            broken.append("<empty>")
            continue
        if raw_target.startswith("<") and raw_target.endswith(">"):
            target = raw_target[1:-1]
        else:
            target = raw_target.split()[0]
        target = target.split("#", 1)[0]
        if (
            not target
            or any(token in target for token in ("<", ">"))
            or target.startswith(("http://", "https://", "mailto:", "/", "~/"))
        ):
            continue

        candidates = [(md_file.parent / target).resolve()]
        if allow_root_fallback:
            candidates.append((root / target).resolve())
        inside = []
        for candidate in candidates:
            try:
                candidate.relative_to(root)
                inside.append(candidate)
            except ValueError:
                pass
        if not inside:
            broken.append(f"{target} (escapes repository)")
        elif not any(candidate.exists() for candidate in inside):
            broken.append(target)

    if broken:
        rel = md_file.relative_to(root)
        raise ValidationError(f"{rel} — broken relative link(s): {', '.join(sorted(set(broken)))}")


def discover_skills(root: Path) -> list[tuple[Path, dict]]:
    """Walk root for .md files, parse frontmatter, return list of (path, metadata)."""
    skills = []
    titles = {}
    for md_file in sorted(root.rglob("*.md")):
        rel = md_file.relative_to(root)

        # Skip excluded directories
        if any(part in SKIP_DIRS for part in rel.parts):
            continue

        # Skip excluded files
        if rel.name in SKIP_FILES:
            continue

        text = md_file.read_text(encoding="utf-8", errors="replace")
        raw_fm = extract_frontmatter(text)
        if raw_fm is None:
            continue

        meta = parse_frontmatter(raw_fm)

        # Validate required fields
        missing = [f for f in REQUIRED_FIELDS if f not in meta or meta[f] == "" or meta[f] == []]
        if missing:
            raise ValidationError(
                f"{rel} — missing required fields: {', '.join(missing)}"
            )

        validation_text = strip_fenced_code(text)
        section_matches = [
            (section, re.search(rf"^## {re.escape(section)}\s*$", validation_text, re.MULTILINE))
            for section in REQUIRED_SECTIONS
        ]
        missing_sections = [section for section, match in section_matches if match is None]
        if missing_sections:
            raise ValidationError(
                f"{rel} — missing required sections: {', '.join(missing_sections)}"
            )

        section_positions = []
        for _, match in section_matches:
            if match is not None:
                section_positions.append(match.start())
        if section_positions != sorted(section_positions):
            raise ValidationError(f"{rel} — required sections are out of order")

        validate_skill_links(root, md_file, validation_text)

        # Validate category
        if meta["category"] not in VALID_CATEGORIES:
            raise ValidationError(
                f"{rel} — invalid category '{meta['category']}' "
                f"(valid: {', '.join(VALID_CATEGORIES)})"
            )

        # Validate list fields before using them for filtering or output.
        for list_field in ("systems", "tags"):
            if not isinstance(meta[list_field], list):
                raise ValidationError(f"{rel} — {list_field} must be a list")

        invalid_systems = sorted(set(meta["systems"]) - VALID_SYSTEMS)
        if invalid_systems:
            raise ValidationError(
                f"{rel} — invalid systems: {', '.join(invalid_systems)} "
                f"(valid: {', '.join(sorted(VALID_SYSTEMS))})"
            )

        invalid_tags = [tag for tag in meta["tags"] if not TAG_PATTERN.fullmatch(tag)]
        if invalid_tags:
            raise ValidationError(
                f"{rel} — invalid tags (use lowercase, hyphenated terms): "
                f"{', '.join(invalid_tags)}"
            )

        title_key = meta["title"].casefold()
        if title_key in titles:
            raise ValidationError(
                f"{rel} — duplicate title {meta['title']!r}; already used by {titles[title_key]}"
            )
        titles[title_key] = rel

        meta["path"] = str(rel)
        skills.append((rel, meta))

    return skills


def check_staleness(
    skills: list[tuple[Path, dict]], warn_days: int, today: date | None = None
) -> None:
    """Validate verification dates and warn about skills older than warn_days."""
    if today is None:
        today = datetime.now(timezone.utc).date()
    for rel, meta in skills:
        lv = meta.get("last_verified", "")
        try:
            # Accept YYYY-MM or YYYY-MM-DD
            if re.match(r"^\d{4}-\d{2}$", lv):
                verified_date = datetime.strptime(lv, "%Y-%m").date()
            elif re.match(r"^\d{4}-\d{2}-\d{2}$", lv):
                verified_date = datetime.strptime(lv, "%Y-%m-%d").date()
            else:
                raise ValidationError(
                    f"{rel} — unparseable last_verified '{lv}'; use YYYY-MM or YYYY-MM-DD"
                )

            if verified_date > today:
                raise ValidationError(f"{rel} — last_verified '{lv}' is in the future")

            delta = (today - verified_date).days
            if delta > warn_days:
                print(
                    f"WARNING: {rel} last verified {lv}, may be outdated.",
                    file=sys.stderr,
                )
        except ValidationError:
            raise
        except ValueError:
            raise ValidationError(
                f"{rel} — unparseable last_verified '{lv}'; use YYYY-MM or YYYY-MM-DD"
            ) from None


def sort_skills(skills: list[tuple[Path, dict]]) -> list[tuple[Path, dict]]:
    """Sort by category then title, both alphabetically."""
    return sorted(skills, key=lambda s: (s[1]["category"], s[1]["title"].lower()))


# ---------------------------------------------------------------------------
# Output generation
# ---------------------------------------------------------------------------


def _yaml_list(items: list[str]) -> str:
    """Format a list as YAML inline: [a, b, c]."""
    return "[" + ", ".join(items) + "]"


def _yaml_escape(s: str) -> str:
    """Escape a string for safe YAML output."""
    # If the string contains characters that could be problematic, quote it
    if any(c in s for c in (":", "#", "'", '"', "\n", "[", "]", "{", "}", ",")):
        escaped = s.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return f'"{s}"'


def render_skills_yaml(skills: list[tuple[Path, dict]]) -> str:
    """Render the deterministic machine-readable registry."""
    lines = [
        "# Auto-generated by scripts/build_registry.py \u2014 do not edit by hand.",
        "# Regenerate with: python scripts/build_registry.py",
        f"skill_count: {len(skills)}",
    ]

    if skills:
        lines.append("skills:")
        for _, meta in skills:
            lines.append(f"  - title: {_yaml_escape(meta['title'])}")
            lines.append(f"    path: {_yaml_escape(meta['path'])}")
            lines.append(f"    category: {meta['category']}")
            lines.append(f"    systems: {_yaml_list(meta['systems'])}")
            lines.append(f"    tags: {_yaml_list(meta['tags'])}")
            # Write description as folded block scalar
            desc = meta.get("description", "").strip()
            lines.append(f"    description: >")
            # Wrap description at ~78 chars for readability
            indent = "      "
            words = desc.split()
            desc_line = ""
            for word in words:
                if desc_line and len(indent) + len(desc_line) + 1 + len(word) > 80:
                    lines.append(indent + desc_line)
                    desc_line = word
                else:
                    desc_line = (desc_line + " " + word).strip() if desc_line else word
            if desc_line:
                lines.append(indent + desc_line)
            lines.append(f'    last_verified: "{meta["last_verified"]}"')
            if meta.get("alcf_docs_url"):
                lines.append(f'    alcf_docs_url: "{meta["alcf_docs_url"]}"')
    else:
        lines.append("skills: []")

    return "\n".join(lines) + "\n"


def render_index_md(skills: list[tuple[Path, dict]]) -> str:
    """Render the deterministic human-readable index."""
    categories = sorted(set(m["category"] for _, m in skills))

    lines = [
        "# ALCF Agent Skills Index",
        "",
        f"> Auto-generated by `scripts/build_registry.py` \u2014 do not edit by hand.",
        f"> Skills: {len(skills)} | Categories: {len(categories)}",
        "",
        "---",
        "",
        "## How to Use",
        "",
        "### For Agents",
        "",
        "1. Load `skills.yaml` from this repository.",
        "2. Filter skills by `systems` (e.g., `aurora`, `polaris`) and/or `tags` to find relevant skills.",
        "3. Fetch the full content of matching skill files (using the `path` field) into your context.",
        "4. Use the loaded skills to inform your responses about ALCF systems.",
        "",
        "### For Humans",
        "",
        "Browse the tables below to find skills by category. Click the title to view the full skill file.",
        "",
        "---",
        "",
    ]

    if not categories:
        lines.append("*No skills found. Add skill files with valid YAML frontmatter to populate this index.*")
        lines.append("")
    else:
        for cat in categories:
            cat_skills = [(r, m) for r, m in skills if m["category"] == cat]
            lines.append(f"## {cat.replace('-', ' ').title()}")
            lines.append("")
            lines.append("| Title | Systems | Tags | Description | Last Verified |")
            lines.append("|-------|---------|------|-------------|---------------|")
            for rel, meta in cat_skills:
                title = meta["title"]
                title_cell = f"[{title}]({meta['path']})"
                systems_cell = ", ".join(meta["systems"])
                tags_cell = ", ".join(meta["tags"])
                desc = meta.get("description", "").strip()
                if len(desc) > 120:
                    desc = desc[:117] + "..."
                desc_cell = desc.replace("|", "\\|")
                lv_cell = meta["last_verified"]
                lines.append(f"| {title_cell} | {systems_cell} | {tags_cell} | {desc_cell} | {lv_cell} |")
            lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the ALCF Agent Skills registry from skill file frontmatter."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root path. Defaults to the parent of the scripts/ directory.",
    )
    parser.add_argument(
        "--warn-stale-days",
        type=int,
        default=180,
        help="Number of days before a skill is considered stale (default: 180).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate skills and check generated files without writing them.",
    )
    args = parser.parse_args()

    if args.root:
        root = args.root.resolve()
    else:
        # Default: parent of the directory containing this script
        root = Path(__file__).resolve().parent.parent

    if not root.is_dir():
        print(f"ERROR: Root path {root} is not a directory.", file=sys.stderr)
        sys.exit(1)

    # Discover and validate skills
    try:
        skills = discover_skills(root)
        check_staleness(skills, args.warn_stale_days)
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    # Sort
    skills = sort_skills(skills)

    # Count categories
    categories = sorted(set(m["category"] for _, m in skills))

    outputs = {
        "skills.yaml": render_skills_yaml(skills),
        "INDEX.md": render_index_md(skills),
    }

    if args.check:
        outdated = [
            name
            for name, expected in outputs.items()
            if not (root / name).is_file()
            or (root / name).read_text(encoding="utf-8") != expected
        ]
        if outdated:
            print(
                f"ERROR: Registry out of date: {', '.join(outdated)}. "
                "Run python scripts/build_registry.py and commit the results.",
                file=sys.stderr,
            )
            return 1
        print(f"Registry is up to date: {len(skills)} skills across {len(categories)} categories.")
        return 0

    for name, content in outputs.items():
        (root / name).write_text(content, encoding="utf-8")

    # Summary
    print(f"Built registry: {len(skills)} skills across {len(categories)} categories.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
