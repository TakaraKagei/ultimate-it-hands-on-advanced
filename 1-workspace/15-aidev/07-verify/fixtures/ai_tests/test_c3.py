"""AI が c3.py と一緒に書いたテスト。"""

import unittest

from c3 import points


class TestPoints(unittest.TestCase):
    def test_regular(self):
        self.assertEqual(points(1000, "regular"), 10)

    def test_gold(self):
        self.assertEqual(points(1000, "gold"), 20)

    def test_birthday(self):
        self.assertEqual(points(1000, "regular", birthday=True), 60)

    def test_returns_int(self):
        self.assertIsInstance(points(250, "silver"), int)

    def test_bad_rank(self):
        with self.assertRaises(ValueError):
            points(100, "platinum")
