"""A01-SEC-002-H2 のチェック内容。"""

import json

from helpers import TARGET, load


def test_1_サイト():
    c = load("csrf")
    assert c.site_of("https://shop.komorebi.co.jp:8443/x") == ("https", "komorebi.co.jp")
    assert c.site_of("http://localhost:8601/") == ("http", "localhost") and c.site_of("http://127.0.0.1:8603/") == ("http", "127.0.0.1")
    assert c.same_site("http://localhost:8601", "http://localhost:8602"), "ポートは見ない"
    assert not c.same_site("http://localhost:8601", "http://127.0.0.1:8601"), "localhost と 127.0.0.1 は別のサイト"
    assert c.same_site("https://a.komorebi.co.jp", "https://b.komorebi.co.jp"), "サブドメインは同じサイト"
    assert not c.same_site("https://a.github.io", "https://b.github.io"), "github.io は公開の接尾辞"
    assert not c.same_site("http://komorebi.co.jp", "https://komorebi.co.jp"), "scheme も見る"


def test_2_SameSiteの決まり():
    c = load("csrf")
    app, cross, same = "http://localhost:8601", "http://127.0.0.1:8603", "http://localhost:8602"
    assert c.cookie_sent("Lax", "navigate_get", cross, app) and not c.cookie_sent("Lax", "form_post", cross, app)
    assert not c.cookie_sent("Lax", "subresource", cross, app) and c.cookie_sent("Lax", "subresource", same, app)
    assert not c.cookie_sent("Strict", "navigate_get", cross, app) and c.cookie_sent("Strict", "form_post", same, app)
    assert c.cookie_sent("None", "form_post", cross, app)


def test_3_トークンとOrigin():
    c = load("csrf")
    t = c.make_token(b"k", "sid1")
    assert len(t) == 64 and c.check_token(b"k", "sid1", t)
    assert not c.check_token(b"k", "sid2", t) and not c.check_token(b"k", "", t) and not c.check_token(b"k", "sid1", "")
    allow = {"http://localhost:8601"}
    assert c.origin_ok({"Origin": "http://localhost:8601"}, allow)
    assert not c.origin_ok({"origin": "http://localhost:8602"}, allow), "同じサイトでも、Origin が違えば拒否"
    assert not c.origin_ok({"Origin": "null", "Sec-Fetch-Site": "cross-site"}, allow)
    assert c.origin_ok({"Sec-Fetch-Site": "same-origin"}, allow) and not c.origin_ok({}, allow)


def test_4_本物のブラウザと比べる():
    c = load("csrf")
    rows = json.loads((TARGET / "fixtures" / "browser.json").read_text(encoding="utf-8"))["rows"]
    pred = c.predict(rows)
    assert len(pred) == 5 and all(p == m for _, _, p, m in pred), "自分の決まりの予想が、ブラウザで測った値と合う"
