"""Check pair construction independently of MLX inference."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from check_speaker import cases


class SpeakerTests(unittest.TestCase):
    def test_condition_pairs(self):
        for explicit in (False, True):
            rows = list(cases(explicit))
            self.assertEqual(len(rows), 36)
            self.assertEqual(len({m[1]["content"] for _, m in rows}), 12)
            for start in range(0, len(rows), 3):
                group = rows[start:start+3]
                self.assertEqual([tag for tag, _ in group], ["base", "hint", "draft"])
                self.assertEqual(len({m[0]["content"] for _, m in group}), 3)
                self.assertEqual(len({m[1]["content"] for _, m in group}), 1)

    def test_explicit_changes_only_drafting(self):
        changed = 0
        for (tag, a), (other, b) in zip(cases(), cases(True)):
            self.assertEqual((tag, a[0]), (other, b[0]))
            original, trial = a[1]["content"], b[1]["content"]
            self.assertEqual(original.split("”")[0], trial.split("”")[0])
            if "开场白" in original:
                self.assertIn("第一人称", trial)
                self.assertIn(original.split("说")[0] + "对", trial)
                changed += 1
            else:
                self.assertEqual(original, trial)
        self.assertEqual(changed, 18)
