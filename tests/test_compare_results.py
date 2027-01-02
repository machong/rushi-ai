import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from compare_local import selection_cases
    from compare_results import evidence_cases, probes, read_run, check_inputs, fingerprint
    from check_current_request import samples


class CompareTest(unittest.TestCase):
    def test_selection_keeps_ties_and_only_removes_old_line(self):
        rows = dict(selection_cases())
        self.assertEqual(len(rows), 32)
        for i in range(4):
            for order in range(2):
                tied = f"{i}-11-{order}"
                self.assertEqual(rows[tied + "-raw"], rows[tied + "-filtered"])
                key = f"{i}-10-{order}"
                original = rows[key + "-raw"][0]["content"].splitlines()
                self.assertEqual(len(original), 4)
                self.assertTrue(original.pop(1 + order).startswith("6月10日"))
                self.assertTrue(original[1].startswith("6月11日"))
                self.assertEqual(original, rows[key + "-filtered"][0]["content"].splitlines())

    def test_evidence_order(self):
        cases = dict(evidence_cases())
        self.assertEqual(len(cases), 16)
        for kind in ("updated", "tied"):
            for i in range(4):
                pair = [cases[f"{kind}-{i}-{j}"] for j in range(2)]
                first, second = [messages[0]["content"].splitlines() for messages in pair]
                self.assertEqual(second, [first[0], first[2], first[1], first[3]])
                self.assertNotEqual(first[1], first[2])
                self.assertEqual(first[1].split("：")[0] == first[2].split("：")[0],
                                 kind == "tied")
        run = {k: dict(input_sha256=fingerprint(m), rendered_sha256="test")
               for k, m in cases.items()}
        self.assertEqual(check_inputs([run, run], evidence_cases), 0)
        run["updated-1-0"]["input_sha256"] = run["updated-1-1"]["input_sha256"]
        with self.assertRaises(ValueError):
            check_inputs([run, run], evidence_cases)

    def test_require_complete_unique_run(self):
        rows = [dict(case=k, model="test", answer="示例", seconds=0.1, peak_mib=1)
                for k, _ in probes()]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.jsonl"

            def check(data):
                path.write_text("".join(json.dumps(r) + "\n" for r in data))
                return read_run(path, "test")

            self.assertEqual(check(rows), check(reversed(rows)))
            for bad in [rows[:-1], rows + rows[:1]]:
                with self.assertRaises(ValueError):
                    check(bad)
            for change in [dict(case="unknown"), dict(model="other"), dict(answer=" "),
                           dict(seconds=float("nan")), dict(peak_mib=-1)]:
                with self.assertRaises(ValueError):
                    check([rows[0] | change] + rows[1:])

    def test_changed_input_fails_but_template_difference_reported(self):
        def sample():
            return {k: dict(input_sha256=fingerprint(m), rendered_sha256="template")
                    for k, m in probes()}

        left, right = sample(), sample()
        self.assertEqual(check_inputs([left, right]), 0)
        row = next(iter(right.values()))
        row["rendered_sha256"] = "different"
        self.assertEqual(check_inputs([left, right]), 1)
        row["input_sha256"] = fingerprint([])
        with self.assertRaises(ValueError):
            check_inputs([left, right])
        del row["input_sha256"]
        with self.assertRaises(ValueError):
            check_inputs([left, right])

    def test_fresh_preference_controls(self):
        rows = list(samples())
        self.assertEqual(len(rows), 24)
        for i in range(0, 24, 6):
            group = rows[i:i+6]
            self.assertEqual(len({pair[0]["content"] for pair in group}), 3)
            for offset in (0, 1):
                self.assertEqual(len({pair[1]["content"] for pair in group[offset::2]}), 1)
            for left, right in zip(group[::2], group[1::2]):
                self.assertEqual(left[0], right[0])
                self.assertNotEqual(left[1], right[1])
