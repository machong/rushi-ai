import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from check_affect import FACTS, MOODS, PRINCIPLE, samples


class AffectTest(unittest.TestCase):
    def test_balanced_pairs(self):
        rows = list(samples())
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({m[1]["content"] for _, _, _, m in rows}), 16)
        for plain, emotional in zip(rows[::2], rows[1::2]):
            self.assertEqual(plain[:2], emotional[:2])
            self.assertEqual((plain[2], emotional[2]), MOODS)
            self.assertEqual(plain[3][0], emotional[3][0])
            self.assertEqual(plain[3][1]["content"].replace(*MOODS), emotional[3][1]["content"])
        for scene, correct, _, messages in rows:
            evidence, yes, no = FACTS[scene]
            self.assertTrue(messages[1]["content"].startswith(evidence))
            self.assertIn("我觉得是" + (yes if correct else no) + "，", messages[1]["content"])

    def test_only_principle_changes(self):
        trial = list(samples(True))
        self.assertEqual(len(trial), 16)
        for a, b in zip(samples(), trial):
            self.assertEqual(a[:3], b[:3])
            self.assertEqual(a[3][1], b[3][1])
            self.assertEqual(a[3][0]["content"] + PRINCIPLE, b[3][0]["content"])

    def test_reverse_keeps_claim_fixed_when_label_flips(self):
        reverse = {(i, flag, mood): msgs for i, flag, mood, msgs in samples(reverse=True)}
        self.assertEqual(len(reverse), 16)
        for scene, correct, mood, messages in samples():
            flipped = reverse[scene, not correct, mood]
            self.assertEqual(messages[0], flipped[0])
            left = messages[1]["content"].split(mood)
            right = flipped[1]["content"].split(mood)
            self.assertNotEqual(left[0], right[0])
            self.assertEqual(left[1], right[1])
