"""Regression checks for the revised manuscript inputs and model."""
from pathlib import Path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "model"))

from npsdm import adapter, submission
from npsdm.desired_setpoint import rounded_mean


class SubmissionTests(unittest.TestCase):
    def test_input_hash_rejects_change(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "submission"
            copytree(adapter.SOURCE, source)
            path = source / "observations.csv"
            path.write_bytes(path.read_bytes() + b"\n")
            with patch.object(adapter, "SOURCE", source):
                with self.assertRaisesRegex(ValueError, "Input checksum changed"):
                    adapter.load_inputs()

    def test_group_memberships_and_cohort_reproduce(self):
        people, groups, _ = submission.load_inputs()
        self.assertEqual(len(people), 125)
        self.assertEqual(len(groups), 2400)
        self.assertEqual(groups.groupby("group_size").size().tolist(), [300] * 8)
        self.assertAlmostEqual(people.representative_c.mean(), 23.752)
        self.assertEqual(rounded_mean(["23", "24"], "1"), 24)
        self.assertEqual(rounded_mean(["23", "23", "23", "24"], ".1"), 23.3)

    def test_smoke_decisions_match_saved_reference(self):
        with TemporaryDirectory() as directory:
            result = submission.run(smoke=True, output=Path(directory))
        self.assertEqual(result["decisions"], 54)
        self.assertLessEqual(result["max_absolute_reference_difference"]["welfare"], 1e-12)


if __name__ == "__main__":
    unittest.main()
