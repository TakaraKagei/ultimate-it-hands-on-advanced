"""A01-AIDEV-007-H2 模範解答：仕様（fixtures/spec.md）から書いたテスト。どの候補でも candidate.py として読む。"""

import unittest

from candidate import points


class TestSpec(unittest.TestCase):
    def test_基本は100円ごとに1ポイント(self):
        self.assertEqual(points(0, "regular"), 0)
        self.assertEqual(points(99, "regular"), 0)
        self.assertEqual(points(100, "regular"), 1)
        self.assertEqual(points(1999, "regular"), 19)

    def test_段階の倍率と切り捨て(self):
        self.assertEqual(points(150, "silver"), 1)      # 1 × 1.5 = 1.5 → 1（金額のままかけると 2 になる）
        self.assertEqual(points(300, "silver"), 4)      # 3 × 1.5 = 4.5 → 4
        self.assertEqual(points(1000, "gold"), 20)

    def test_誕生日は500円以上(self):
        self.assertEqual(points(499, "regular", birthday=True), 4)
        self.assertEqual(points(500, "regular", birthday=True), 55)
        self.assertEqual(points(500, "regular"), 5)

    def test_上限は誕生日もふくめて1000(self):
        self.assertEqual(points(100_000, "regular"), 1000)
        self.assertEqual(points(60_000, "gold", birthday=True), 1000)
        self.assertEqual(points(95_000, "regular", birthday=True), 1000)
        self.assertEqual(points(94_900, "regular", birthday=True), 999)

    def test_おかしな入力はValueError(self):
        for bad in (-1, -100, True, 100.0, "100"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                points(bad, "regular")
        with self.assertRaises(ValueError):
            points(100, "platinum")
        with self.assertRaises(ValueError):
            points(100, "Gold")

    def test_戻り値は整数(self):
        for amt in (0, 150, 250, 999):
            self.assertIs(type(points(amt, "silver")), int)
