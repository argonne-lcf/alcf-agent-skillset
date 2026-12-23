import importlib.util
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_registry.py"
SPEC = importlib.util.spec_from_file_location("build_registry", BUILD_SCRIPT)
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)

VALID_SKILL = """---
title: "Probe Skill"
category: systems
systems: [aurora]
tags: [systems, probe]
description: >
  A probe skill used by registry tests.
last_verified: "2000-01"
---

## Purpose
Probe registry behavior.

## Prerequisites
None.

## Key Facts
- Probe.

## Examples
```bash
true
```

## Common Pitfalls
None.

## See Also
None.
"""


class RegistryCliTests(unittest.TestCase):
    def run_builder(self, files, *args):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative_path, content in files.items():
                path = root / relative_path
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--root", str(root), *args],
                text=True,
                capture_output=True,
                check=False,
            )
            outputs = {
                name: (root / name).read_text(encoding="utf-8")
                for name in ("skills.yaml", "INDEX.md")
                if (root / name).exists()
            }
            return result, outputs

    def test_invalid_category_fails_without_writing_outputs(self):
        result, outputs = self.run_builder(
            {"bad.md": VALID_SKILL.replace("category: systems", "category: mars")}
        )

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("invalid category", result.stderr)
        self.assertEqual(outputs, {})

    def test_missing_required_field_fails_without_writing_outputs(self):
        result, outputs = self.run_builder(
            {"bad.md": VALID_SKILL.replace('title: "Probe Skill"\n', "")}
        )

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing required fields: title", result.stderr)
        self.assertEqual(outputs, {})

    def test_unknown_system_fails_without_writing_outputs(self):
        result, outputs = self.run_builder(
            {"bad.md": VALID_SKILL.replace("systems: [aurora]", "systems: [mars]")}
        )

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("invalid systems", result.stderr)
        self.assertEqual(outputs, {})

    def test_invalid_tag_format_fails_without_writing_outputs(self):
        result, outputs = self.run_builder(
            {"bad.md": VALID_SKILL.replace("tags: [systems, probe]", "tags: [Bad_Tag]")}
        )

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("invalid tags", result.stderr)
        self.assertEqual(outputs, {})

    def test_systems_and_tags_must_be_lists(self):
        cases = {
            "systems": VALID_SKILL.replace("systems: [aurora]", "systems: aurora"),
            "tags": VALID_SKILL.replace("tags: [systems, probe]", "tags: systems"),
        }
        for field, content in cases.items():
            with self.subTest(field=field):
                result, outputs = self.run_builder({"bad.md": content})
                self.assertNotEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"{field} must be a list", result.stderr)
                self.assertEqual(outputs, {})

    def test_duplicate_titles_fail_without_writing_outputs(self):
        result, outputs = self.run_builder({"a.md": VALID_SKILL, "b.md": VALID_SKILL})

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("duplicate title", result.stderr)
        self.assertEqual(outputs, {})

    def test_invalid_or_future_verification_dates_fail(self):
        cases = {
            "malformed": (
                VALID_SKILL.replace('last_verified: "2000-01"', 'last_verified: "December"'),
                "unparseable last_verified",
            ),
            "future": (
                VALID_SKILL.replace('last_verified: "2000-01"', 'last_verified: "2099-12"'),
                "is in the future",
            ),
        }
        for name, (content, expected_error) in cases.items():
            with self.subTest(case=name):
                result, outputs = self.run_builder({"bad.md": content})
                self.assertNotEqual(result.returncode, 0, result.stderr)
                self.assertIn(expected_error, result.stderr)
                self.assertEqual(outputs, {})

    def test_missing_required_body_section_fails(self):
        content = VALID_SKILL.replace("## See Also\nNone.\n", "")
        result, outputs = self.run_builder({"bad.md": content})

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing required sections: See Also", result.stderr)
        self.assertEqual(outputs, {})

    def test_required_body_sections_must_be_in_order(self):
        content = VALID_SKILL.replace(
            "## Purpose\nProbe registry behavior.\n\n## Prerequisites",
            "## Prerequisites\nProbe registry behavior.\n\n## Purpose",
        )
        result, outputs = self.run_builder({"bad.md": content})

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("required sections are out of order", result.stderr)
        self.assertEqual(outputs, {})

    def test_broken_relative_skill_link_fails(self):
        content = VALID_SKILL.replace("## See Also\nNone.", "## See Also\n- [Missing](missing.md)")
        result, outputs = self.run_builder({"nested/bad.md": content})

        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("broken relative link", result.stderr)
        self.assertIn("missing.md", result.stderr)
        self.assertEqual(outputs, {})

    def test_empty_markdown_link_fails_cleanly(self):
        content = VALID_SKILL.replace("## See Also\nNone.", "## See Also\n- [Empty]()")
        result, outputs = self.run_builder({"nested/bad.md": content})

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("broken relative link", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(outputs, {})

    def test_headings_inside_code_fences_do_not_count(self):
        content = VALID_SKILL.replace(
            "## See Also\nNone.",
            "```md\n## See Also\n- [Missing](missing.md)\n```",
        )
        result, outputs = self.run_builder({"bad.md": content})

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("missing required sections: See Also", result.stderr)
        self.assertEqual(outputs, {})

    def test_links_inside_code_fences_are_ignored(self):
        content = VALID_SKILL.replace(
            "```bash\ntrue\n```",
            "```md\n[Missing](missing.md)\n`fake.md`\n```",
        )
        result, outputs = self.run_builder({"good.md": content})

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skills.yaml", outputs)
        self.assertIn("INDEX.md", outputs)

    def test_generated_outputs_exclude_wall_clock_and_stale_state(self):
        old_skill = VALID_SKILL.replace('last_verified: "2000-01"', 'last_verified: "2020-01"')
        warn_result, warn_outputs = self.run_builder(
            {"old.md": old_skill}, "--warn-stale-days", "0"
        )
        fresh_result, fresh_outputs = self.run_builder(
            {"old.md": old_skill}, "--warn-stale-days", "99999"
        )

        self.assertEqual(warn_result.returncode, 0, warn_result.stderr)
        self.assertEqual(fresh_result.returncode, 0, fresh_result.stderr)
        self.assertEqual(warn_outputs, fresh_outputs)
        self.assertNotIn("generated:", warn_outputs["skills.yaml"])
        self.assertNotIn("stale:", warn_outputs["skills.yaml"])
        self.assertNotIn("Last built:", warn_outputs["INDEX.md"])
        self.assertNotIn("⚠️", warn_outputs["INDEX.md"])

    def test_staleness_accepts_an_explicit_reference_date(self):
        skills = [(Path("skill.md"), {"last_verified": "2026-12-31"})]

        with self.assertRaisesRegex(builder.ValidationError, "is in the future"):
            builder.check_staleness(skills, 180, today=date(2026, 12, 30))
        builder.check_staleness(skills, 180, today=date(2026, 12, 31))

    def test_check_mode_verifies_freshness_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "probe.md"
            skill.write_text(VALID_SKILL, encoding="utf-8")

            def run(*args):
                return subprocess.run(
                    [sys.executable, str(BUILD_SCRIPT), "--root", str(root), *args],
                    text=True,
                    capture_output=True,
                    check=False,
                )

            built = run()
            self.assertEqual(built.returncode, 0, built.stderr)
            original = {
                name: (root / name).read_text(encoding="utf-8")
                for name in ("skills.yaml", "INDEX.md")
            }

            checked = run("--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertEqual(
                original,
                {name: (root / name).read_text(encoding="utf-8") for name in original},
            )

            skill.write_text(
                VALID_SKILL.replace("A probe skill", "A changed probe skill"),
                encoding="utf-8",
            )
            stale = run("--check")
            self.assertNotEqual(stale.returncode, 0, stale.stderr)
            self.assertIn("out of date", stale.stderr)
            self.assertEqual(
                original,
                {name: (root / name).read_text(encoding="utf-8") for name in original},
            )


if __name__ == "__main__":
    unittest.main()
