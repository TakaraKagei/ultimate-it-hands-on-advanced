"""order のテスト（教材用：中身のかわりに、決まった時間かかる処理をする）。"""

import time
import unittest


class TestOrder(unittest.TestCase):
    def test_slow_part(self):
        time.sleep(12.0)
        self.assertTrue(True)
