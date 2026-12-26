"""import_csv のテスト（教材用：中身のかわりに、決まった時間かかる処理をする）。"""

import time
import unittest


class TestImportCsv(unittest.TestCase):
    def test_slow_part(self):
        time.sleep(6.0)
        self.assertTrue(True)
