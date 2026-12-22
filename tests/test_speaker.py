"""Check pair construction independently of MLX inference."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from check_speaker import audience_cases, cases
    from compare_local import probes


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

    def test_only_listener_changes(self):
        prompts = set()
        for transfer in (False, True):
            rows = list(audience_cases(transfer))
            self.assertEqual(len(rows), 12)
            for (generic, a), (target, b) in zip(rows[::2], rows[1::2]):
                self.assertEqual(generic, "对方")
                self.assertEqual(a[0], b[0])
                left, right = a[1]["content"], b[1]["content"]
                self.assertIn("对对方说", left)
                self.assertEqual(left.replace("对对方说", f"对{target}说"), right)
                prompts.update((left, right))
        self.assertEqual(len(prompts), 24)

    def test_model_comparison_is_fixed(self):
        rows = list(probes())
        self.assertEqual(rows, list(probes()))
        self.assertEqual(len(set(label for label, _ in rows)), 33)
        self.assertEqual(len(rows), 33)
        for _, messages in rows:
            self.assertEqual([m["role"] for m in messages], ["system", "user"])
        for transfer in (False, True):
            plain = list(audience_cases(transfer))
            direct = list(audience_cases(transfer, True))
            self.assertEqual(len(direct), len(plain))
            for (a, left), (b, right) in zip(plain, direct):
                self.assertEqual((a, left[0]), (b, right[0]))
                self.assertTrue(right[1]["content"].startswith(left[1]["content"]))
                self.assertNotEqual(left[1], right[1])
