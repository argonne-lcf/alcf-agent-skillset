import os
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT = Path(os.environ.get("ALCF_SKILLSET_ROOT", REPO_ROOT))


class RepositoryContentTests(unittest.TestCase):
    def read(self, relative_path):
        return (TEST_ROOT / relative_path).read_text(encoding="utf-8")

    def test_aurora_queue_guidance_matches_official_2026_12_docs(self):
        # Cross-checked 2026-12-23 against:
        # https://docs.alcf.anl.gov/aurora/running-jobs-aurora/
        overview = self.read("systems/aurora/overview.md")
        etiquette = self.read("agents/etiquette.md")

        self.assertIn("| debug-scaling | 2-256 |", overview)
        self.assertIn("medium: 1025-1999/18h", overview)
        self.assertIn("large: 2000-10624/24h", overview)
        self.assertNotIn("1 running plus 1 queued", overview + etiquette)
        self.assertNotIn("1025-1919", overview)
        self.assertNotIn("1920-10624", overview)

    def test_aurora_capacity_limit_discrepancy_is_explicit(self):
        # Live qstat -Qf capacity checked 2026-12-23, plus the current ALCF guide:
        # https://docs.alcf.anl.gov/aurora/running-jobs-aurora/
        overview = self.read("systems/aurora/overview.md")
        normalized = " ".join(overview.split())

        self.assertIn("max_run = 2", normalized)
        self.assertIn("max_queued = 5", normalized)
        self.assertIn("Max 5 jobs queued or running, 2 jobs running per user", normalized)
        self.assertIn("Do not infer a combined total", normalized)
        self.assertIn("confirm the combined-limit semantics with ALCF", normalized)

    def test_remote_bash_docs_use_the_corrected_crux_endpoint(self):
        old_uuid = "d01d0c83-e570-4977-9170-1b8f2316e7c6"
        new_uuid = "fd8b54bb-9452-411d-8e3a-09408156a886"
        paths = (
            "remote-bash/SKILL.md",
            "globus/globus-compute-multiuser-endpoints.md",
        )
        for path in paths:
            with self.subTest(path=path):
                content = self.read(path)
                self.assertIn(new_uuid, content)
                self.assertNotIn(old_uuid, content)

    def test_remote_bash_examples_are_not_machine_user_specific(self):
        content = self.read("remote-bash/SKILL.md")
        self.assertNotIn("/eagle/Auriga", content)
        self.assertNotIn("csimpson", content)

    def test_pytorch_template_does_not_claim_an_unbacked_benchmark(self):
        content = self.read("software/frameworks/pytorch-ddp-polaris.md")
        self.assertIn("not a runnable benchmark", content)
        self.assertNotIn("Tokens/sec", content)


if __name__ == "__main__":
    unittest.main()
