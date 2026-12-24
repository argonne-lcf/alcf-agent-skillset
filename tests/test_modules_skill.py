import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = REPO_ROOT / "software" / "modules.md"


class ModulesSkillTests(unittest.TestCase):
    def read_skill(self):
        if not SKILL_PATH.exists():
            self.fail(f"Missing modules skill: {SKILL_PATH}")
        return SKILL_PATH.read_text(encoding="utf-8")

    def test_skill_has_required_frontmatter_and_sections(self):
        content = self.read_skill()
        for field in (
            'title: "Environment Modules and ALCF Spack Stacks"',
            "category: software",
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

    def test_module_commands_and_spack_oddities_are_documented(self):
        content = self.read_skill()
        normalized = " ".join(content.lower().replace("`", "").replace("$", "").split())
        for command in (
            "module avail",
            "module list",
            "module use /soft/modulefiles",
            "module load spack-pe-base",
            "module load cmake",
            "module --show-hidden avail",
            "module whatis",
            "module show",
            "module unload",
            "module purge",
            "module help",
            "module spider",
            "module is-avail",
        ):
            with self.subTest(command=command):
                self.assertIn(command, normalized)

        for oddity in (
            "spack-pe-base",
            "metamodule",
            "modulepath",
            "hidden",
            "dependencies",
            "lmod",
            "hierarchical",
            "reloaded",
            "compatibility",
            "/soft",
            "conflict",
            "manually resolve",
            "sanitize",
            "package_root",
            "rpath",
            "ld_library_path",
            "login shell",
            "module: command not found",
            "pbs submit script",
        ):
            with self.subTest(oddity=oddity):
                self.assertIn(oddity, normalized)

        for citation in ("[1]", "[2]", "[3]", "[4]", "[5]", "[6]", "[7]", "[8]"):
            self.assertIn(citation, content)

        self.assertIn("#!/bin/bash -l", content)
        pbs_block = content.split("### PBS submit script", 1)[1].split("```bash", 1)[1].split("```", 1)[0]
        self.assertIn("#!/bin/bash -l", pbs_block)
        self.assertIn("set -eo pipefail", pbs_block)
        self.assertNotIn("set -u", pbs_block)

    def test_registry_contains_one_modules_entry(self):
        registry = (REPO_ROOT / "skills.yaml").read_text(encoding="utf-8")
        index = (REPO_ROOT / "INDEX.md").read_text(encoding="utf-8")
        entry = 'path: "software/modules.md"'
        declared_count = int(registry.split("skill_count: ", 1)[1].splitlines()[0])
        actual_count = registry.count("\n  - title: ")

        self.assertEqual(registry.count(entry), 1)
        self.assertEqual(declared_count, actual_count)
        self.assertIn(f"Skills: {declared_count}", index)
        self.assertIn("(software/modules.md)", index)
        entry_block = registry.split(entry, 1)[1].split("\n  - title:", 1)[0]
        self.assertIn("modules", entry_block)
        self.assertIn("spack", entry_block)
        self.assertIn("modules", index)
        self.assertIn("spack", index)


if __name__ == "__main__":
    unittest.main()
