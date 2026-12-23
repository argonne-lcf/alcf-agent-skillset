import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = REPO_ROOT / "storage" / "lustre-best-practices.md"


class LustreSkillTests(unittest.TestCase):
    def read_skill(self):
        if not SKILL_PATH.exists():
            self.fail(f"Missing Lustre skill: {SKILL_PATH}")
        return SKILL_PATH.read_text(encoding="utf-8")

    def test_skill_has_required_frontmatter_and_sections(self):
        content = self.read_skill()
        for field in (
            'title: "Lustre Best Practices on ALCF Systems"',
            "category: storage",
            "systems: [aurora, polaris, crux]",
            'last_verified: "2026-12"',
            "alcf_docs_url:",
        ):
            self.assertIn(field, content)

        sections = (
            "## Purpose",
            "## Prerequisites",
            "## Key Facts",
            "## Examples",
            "## Common Pitfalls",
            "## See Also",
        )
        positions = [content.index(section) for section in sections]
        self.assertEqual(positions, sorted(positions))
        self.assertLessEqual(len(content.splitlines()), 180)

    def test_basic_commands_and_safety_are_documented(self):
        content = self.read_skill()
        normalized = " ".join(content.lower().replace("`", "").split())
        for command in (
            "lfs help",
            "lfs df",
            "lfs osts",
            "lfs getstripe",
            "lfs setstripe",
            "myquota",
            "myprojectquotas",
            "du -chs * .[^.]* | sort -hr",
        ):
            with self.subTest(command=command):
                self.assertIn(command, normalized)

        for guidance in (
            "lfs getstripe -d",
            "polaris and crux were not reachable",
            "lfs setstripe was not executed",
            "existing file",
            "inherit",
            "stripe_offset",
            "not backed up",
        ):
            with self.subTest(guidance=guidance):
                self.assertIn(guidance, normalized)

        self.assertIn("lfs getstripe -c -S", content)

        for citation in ("[1]", "[2]", "[7]", "[8]"):
            self.assertIn(citation, content)

    def test_registry_contains_one_lustre_entry(self):
        registry = (REPO_ROOT / "skills.yaml").read_text(encoding="utf-8")
        index = (REPO_ROOT / "INDEX.md").read_text(encoding="utf-8")
        entry = 'path: "storage/lustre-best-practices.md"'
        declared_count = int(registry.split("skill_count: ", 1)[1].splitlines()[0])
        actual_count = registry.count("\n  - title: ")

        self.assertEqual(registry.count(entry), 1)
        self.assertEqual(declared_count, actual_count)
        self.assertIn(f"Skills: {declared_count}", index)
        self.assertIn("(storage/lustre-best-practices.md)", index)


if __name__ == "__main__":
    unittest.main()
