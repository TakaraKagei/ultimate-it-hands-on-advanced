import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from menu import total  # noqa: E402


class TestMenu(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([(500, 2), (300, 1)]), 1430)
