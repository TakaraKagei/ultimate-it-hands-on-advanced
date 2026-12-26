"""shop_hours のテスト（教材用：中身のかわりに、決まった時間かかる処理をする）。"""

import time
import unittest


class TestShopHours(unittest.TestCase):
    def test_slow_part(self):
        time.sleep(0.4)
        self.assertTrue(True)
