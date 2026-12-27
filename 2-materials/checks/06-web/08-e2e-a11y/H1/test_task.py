"""A01-WEB-008-H1 のチェック内容。"""

from helpers import TARGET, load

YAMADA = (TARGET / "app" / "yamada.html").read_text()
GOOD = (TARGET / "app" / "good.html").read_text()


def test_1_役割():
    a = load("a11y")
    root = a.parse('<button>a</button><a href="/">b</a><a>c</a><input type="checkbox"><input type="number"><input><img alt=""><h2>x</h2>')
    roles = [a.role(n) for n in a.walk(root)]
    assert roles == ["button", "link", None, "checkbox", "spinbutton", "textbox", "presentation", "heading"]


def test_2_名前():
    a = load("a11y")
    h = '<label for="q">数</label><input id="q"><label><input type="radio"> ブレンド</label>' \
        '<button aria-label="カート"><img src="c.svg" alt=""></button><button><img src="c.svg" alt="検索"></button>' \
        '<span id="t">送る</span><button aria-labelledby="t">x</button><input placeholder="名前">'
    names = [(r, n) for r, n, _ in a.tree(h)]
    assert names == [("textbox", "数"), ("radio", "ブレンド"), ("button", "カート"), ("button", "検索"),
                     ("img", "検索"), ("button", "送る"), ("textbox", "名前")]


def test_3_山田さんの画面の問題():
    a = load("a11y")
    codes = sorted({c for c, _ in a.audit(YAMADA)})
    assert codes == sorted(["missing-lang", "heading-skip", "placeholder-only-label", "positive-tabindex",
                            "button-no-name", "img-no-alt", "duplicate-id"])
    assert ("duplicate-id", 21) in a.audit(YAMADA)
    assert a.audit(GOOD) == []


def test_4_クリックだけのdiv():
    a = load("a11y")
    h = '<html lang="ja"><div onclick="go()">注文する</div><li onclick="x()">a</li><button onclick="y()">b</button></html>'
    assert [c for c, _ in a.audit(h)] == ["click-on-noninteractive", "click-on-noninteractive"]
