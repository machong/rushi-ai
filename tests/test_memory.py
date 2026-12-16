import tempfile
import unittest
from pathlib import Path
from scripts.local_memory import context, profile


class MemoryTest(unittest.TestCase):
    def test_isolation_pause_delete(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            a, b = "a"*64, "b"*64
            data = profile(a, home=home)
            data["about"] = "示例用户"
            profile(a, data, home)
            self.assertIn("示例用户", context(profile(a, home=home)))
            self.assertFalse(context(profile(b, home=home)))
            data["enabled"] = False
            self.assertFalse(context(profile(a, data, home)))
            profile(a, "delete", home)
            self.assertFalse(list(home.iterdir()))
            for key in ["../", "", None]:
                with self.assertRaises(ValueError):
                    profile(key, home=home)
