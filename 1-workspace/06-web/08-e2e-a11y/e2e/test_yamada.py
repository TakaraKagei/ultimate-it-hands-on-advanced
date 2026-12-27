"""山田さんの E2E テスト：決めた秒だけ待ってから、CSS のクラスで「注文する」を押す。"""

import time


def test_order(page, base):
    page.goto(f"{base}/yamada.html")
    time.sleep(0.5)                       # 画面ができるまで待つ（つもり）
    page.click("div.btn-3", timeout=100)  # 見た目のクラスで探す
    assert page.inner_text("#result") == "ご注文を受けつけました"
