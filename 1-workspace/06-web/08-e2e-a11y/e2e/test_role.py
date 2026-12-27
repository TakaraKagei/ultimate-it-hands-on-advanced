"""役割と名前で探す E2E テスト。Playwright は、要素が操作できるようになるまで自動で待つ。"""

from playwright.sync_api import expect


def test_order(page, base):
    page.goto(f"{base}/good.html")
    page.get_by_role("radio", name="ブレンド").check()
    page.get_by_role("button", name="注文する").click()
    expect(page.get_by_role("status")).to_have_text("ご注文を受けつけました")
