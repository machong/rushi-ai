"""Verify the development matrix without loading a model or a user profile."""
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from check_preference import cases, UNCLEAR


class PreferenceTest(unittest.TestCase):
    def test_paired_controls(self):
        baseline = list(cases())
        self.assertEqual(len(baseline), 9)
        self.assertEqual(len({(s, m[1]["content"]) for s, m in baseline}), 9)
        for selective in (True, False):
            experiment = list(cases("marker", selective))
            self.assertEqual(len(experiment), len(baseline))
            for (style, base), (other, trial) in zip(baseline, experiment):
                self.assertEqual(style, other)
                self.assertEqual(base[1], trial[1])
                uncertain = base[1]["content"].endswith(UNCLEAR)
                suffix = "marker" if uncertain or not selective else ""
                self.assertEqual(trial[0]["content"], base[0]["content"] + suffix)
