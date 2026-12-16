"""第四分原话候选的离线回归检查，不评定经义和授权。"""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_review_pilot import ROOT, prepare

PILOT = ROOT / "data/candidates/diamond-review-pilot-v001/candidates.jsonl"


@unittest.skipUnless(PILOT.exists(), "本机未保存第四分审核包")
class ReviewPilotTests(unittest.TestCase):
    def test_original_evidence_and_pending_status(self):
        with tempfile.TemporaryDirectory() as directory:
            expected = prepare(Path(directory) / "replay")
        actual = [json.loads(line) for line in PILOT.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(actual), 4)
        self.assertEqual(len(expected), len(actual))
        for row, replay in zip(actual, expected):
            with self.subTest(candidate=row["id"]):
                self.assertEqual(row, replay)
                self.assertEqual(row["teacher"], "星云大师")
                self.assertEqual(row["commentary_source_url"],
                                 "https://books.masterhsingyun.org/ArticleDetail/artcle260")
                self.assertEqual(row["reference_answer"], row["commentary_excerpt"])
                self.assertEqual(row["review_status"], "pending")
                self.assertEqual(row["license_status"], "pending")
                self.assertIsNone(row["split"])
