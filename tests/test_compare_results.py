import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from compare_results import probes, read_run


class CompareTest(unittest.TestCase):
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
