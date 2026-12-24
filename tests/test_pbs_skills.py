import contextlib
import io
import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT = Path(os.environ.get("ALCF_SKILLSET_ROOT", REPO_ROOT))

PBS_SKILLS = {
    "qstat": "jobs/qstat.md",
    "qsub": "jobs/qsub.md",
    "pbs_rstat": "jobs/pbs-rstat.md",
    "pbsnodes": "jobs/pbsnodes.md",
}


class PbsSkillContentTests(unittest.TestCase):
    def read(self, relative_path):
        return (TEST_ROOT / relative_path).read_text(encoding="utf-8")

    def run_node_summary(self, payload):
        content = self.read(PBS_SKILLS["pbsnodes"])
        marker = "pbsnodes -F json -a | python3 -c '\n"
        snippet = content.split(marker, 1)[1].split("\n'\n```", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "summary.py"
            script.write_text(snippet, encoding="utf-8")
            stdout = io.StringIO()
            with patch("sys.stdin", io.StringIO(json.dumps(payload))), contextlib.redirect_stdout(stdout):
                runpy.run_path(str(script), run_name="__main__")
        return stdout.getvalue()

    def test_pbs_skills_are_present_and_concise(self):
        for name, path in PBS_SKILLS.items():
            with self.subTest(skill=name):
                content = self.read(path)
                self.assertLessEqual(len(content.splitlines()), 160)
                self.assertIn("category: jobs", content)
                self.assertIn("systems: [aurora, polaris]", content)

    def test_qstat_covers_queue_structure_depth_and_job_history(self):
        content = self.read(PBS_SKILLS["qstat"])
        for expected in (
            "qstat -Q",
            "qstat -Qf <queue>",
            'qstat -u "$USER"',
            "qstat -x -f <jobid>",
            "Tot",
            "Que",
            "Run",
            "Hld",
            "enabled = True",
            "started = True",
            "point-in-time",
            "Exit_status",
        ):
            self.assertIn(expected, content)

    def test_qsub_skill_is_minimal_and_fail_closed(self):
        content = self.read(PBS_SKILLS["qsub"])
        for expected in (
            "#PBS -A <project>",
            "#PBS -q <queue>",
            "#PBS -l select=1",
            "#PBS -l walltime=00:30:00",
            "#PBS -l filesystems=<fs1:fs2>",
            "qsub job.pbs",
            "job ID",
            "No job ID",
            "PBS directives do not expand shell variables",
            "qstat -Bf",
            "No new job was submitted",
        ):
            self.assertIn(expected, content)

    def test_reservation_skill_distinguishes_reservations_from_capacity(self):
        content = self.read(PBS_SKILLS["pbs_rstat"])
        for expected in (
            "pbs_rstat",
            "pbs_rstat -f <resv_id>",
            "Empty output",
            "does not prove",
            "Authorized_Users",
            "relative",
        ):
            self.assertIn(expected, content)

    def test_node_skill_uses_correct_command_and_tested_json_shape(self):
        content = self.read(PBS_SKILLS["pbsnodes"])
        for expected in (
            "`pbs_nodes` is not the standard command",
            "pbsnodes -F json <node>",
            'd.get("nodes", d)',
            'isinstance(n, dict)',
            "free nodes do not override",
            "query forms only",
        ):
            self.assertIn(expected, content)
        self.assertNotIn("pbs_nodes -F", content)

    def test_node_summary_filters_metadata_for_dict_and_list_roots(self):
        cases = (
            ({"nodes": {"node-a": {"state": "free"}, "metadata": 7}, "other": 3}, {"free": 1}),
            ([{"state": "free"}, 7, {"state": "down"}], {"free": 1, "down": 1}),
        )
        for payload, expected_counts in cases:
            with self.subTest(payload=payload):
                output = self.run_node_summary(payload)
                for state, count in expected_counts.items():
                    self.assertIn(f"'{state}': {count}", output)

    def test_registry_contains_all_four_pbs_skills(self):
        registry = self.read("skills.yaml")
        declared_count = int(registry.split("skill_count: ", 1)[1].splitlines()[0])
        actual_count = registry.count("\n  - title: ")
        self.assertEqual(declared_count, actual_count)
        self.assertGreaterEqual(declared_count, 22)
        for path in PBS_SKILLS.values():
            self.assertIn(f'path: "{path}"', registry)


if __name__ == "__main__":
    unittest.main()
