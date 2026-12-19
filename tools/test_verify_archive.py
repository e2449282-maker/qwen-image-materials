"""Negative tests for the course evidence audit. No GPU or model files needed."""

import unittest

from verify_archive import BATCH, analysis, check_manifest


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.meta = analysis.read_json(BATCH / "batch.json")
        self.jobs = self.meta["scheduled_runs"].copy()
        self.digest = self.meta["suite_sha256"]

    def test_duplicated_run_is_rejected(self):
        self.meta["scheduled_runs"][-1] = self.jobs[0]
        with self.assertRaisesRegex(ValueError, "duplicated"):
            check_manifest(self.meta, self.jobs, self.digest)

    def test_workload_fingerprint_is_required(self):
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            check_manifest(self.meta, self.jobs, "0" * 64)

    def test_image_substitution_is_rejected(self):
        folder = BATCH / self.jobs[0]
        row = analysis.read_json(folder / "run.json")
        row["image_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            analysis.verify_output(folder, row)

    def test_output_path_is_the_only_ignored_retry_argument(self):
        row = analysis.read_json(BATCH / self.jobs[0] / "run.json")
        original = row["command"]
        changed = original.copy()
        changed[changed.index("--output") + 1] = "retry.png"
        self.assertEqual(analysis.normalize_command(original), analysis.normalize_command(changed))
        changed[changed.index("--seed") + 1] = "1"
        self.assertNotEqual(analysis.normalize_command(original), analysis.normalize_command(changed))


if __name__ == "__main__":
    unittest.main()
