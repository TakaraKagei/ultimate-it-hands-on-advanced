import unittest


class T(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(420 + 420 * 10 // 100, 462)
