import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    import public_probes as public
    from validate_public import validate


class PublicTests(unittest.TestCase):
    def test_only_reviewed_user_text(self):
        cases = list(public.public_cases())
        self.assertEqual(len({m[0]["content"] for _, m in cases}), 27)
        original = list(public.probes())
        for _, messages in original:
            messages[0]["content"] = "private sentinel"
        with patch.object(public, "probes", return_value=original):
            self.assertEqual(list(public.public_cases()), cases)
            with patch.dict(original[-1][1][-1], role="system"):
                with self.assertRaises(ValueError):
                    next(public.public_cases())
            original[-1][1][-1]["content"] = "unexpected"
            with self.assertRaises(ValueError):
                next(public.public_cases())

    def test_reject_wrong_results(self):
        rows = [dict(case=k, input_sha256=public.fingerprint(m), model="fixture", answer="示例")
                for k, m in public.public_cases()]
        lines = list(map(json.dumps, rows))
        self.assertEqual(validate(reversed(lines), "fixture"), 27)
        for bad in [lines[:-1], lines + lines[:1], [lines[0][:-1] + ',"answer":"x"}'] + lines[1:]]:
            with self.assertRaises(ValueError):
                validate(bad, "fixture")
        for change in [dict(model="other"), dict(case="unknown"), dict(answer=" "),
                       dict(input_sha256="wrong"), dict(memory="unexpected")]:
            with self.assertRaises(ValueError):
                validate([json.dumps(rows[0] | change)] + lines[1:], "fixture")
