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

    def test_cross_scene_controls(self):
        baseline = list(cases(cross=True))
        trial = list(cases("marker", cross=True))
        self.assertEqual(len(baseline), 18)
        self.assertEqual(len(trial), 18)
        self.assertEqual(len({(s, m[1]["content"]) for s, m in baseline}), 18)
        for (style, original), (other, changed) in zip(baseline, trial):
            self.assertEqual(style, other)
            self.assertEqual(original[1], changed[1])
            self.assertEqual(original[0]["content"] + "marker", changed[0]["content"])

    def test_explicit_target_only_changes_uncertain_requests(self):
        base = list(cases(cross=True))
        variant = list(cases(cross=True, explicit=True))
        self.assertEqual(len(variant), 18)
        changed = 0
        for (a, left), (b, right) in zip(base, variant):
            self.assertEqual((a, left[0]), (b, right[0]))
            if left[1] != right[1]:
                changed += 1
                self.assertIn("还没想好", left[1]["content"])
                self.assertIn("向你倾诉", right[1]["content"])
        self.assertEqual(changed, 6)
