"""A01-WEB-002-H1 のチェック内容。"""

from helpers import load

D = "Fri, 25 Dec 2026 12:00:00 GMT"


def test_1_CacheControlを読む():
    P = load("cachepolicy")
    # 本物の CDN（jsdelivr）が返した値
    assert P.parse_cc("public, max-age=31536000, s-maxage=31536000, immutable") == {
        "public": True, "max-age": "31536000", "s-maxage": "31536000", "immutable": True}
    assert P.parse_cc('No-Cache="Set-Cookie", MAX-AGE=0') == {"no-cache": "Set-Cookie", "max-age": "0"}
    assert P.parse_cc(None) == {} and P.parse_cc("") == {}
    assert P.h({"cache-CONTROL": "x"}, "Cache-Control") == "x" and P.h({}, "ETag") is None


def test_2_新しさの長さ():
    P = load("cachepolicy")
    assert P.freshness_lifetime({"Cache-Control": "max-age=60, s-maxage=600"}) == 600
    assert P.freshness_lifetime({"Cache-Control": "max-age=60, s-maxage=600"}, shared=False) == 60
    assert P.freshness_lifetime({"Expires": "Fri, 25 Dec 2026 12:05:00 GMT", "Date": D}) == 300
    assert P.freshness_lifetime({"Expires": "0", "Date": D}) == 0, "読めない Expires は、もう古い"
    assert P.freshness_lifetime({"Cache-Control": "max-age=10", "Expires": "Fri, 25 Dec 2026 13:00:00 GMT", "Date": D}) == 10
    assert P.freshness_lifetime({"Date": D, "Last-Modified": "Wed, 25 Nov 2026 12:00:00 GMT"}) == 259200, \
        "何も書いていなくても、Last-Modified から30日の10%＝3日"
    assert P.freshness_lifetime({"Date": D}) == 0


def test_3_年齢():
    P = load("cachepolicy")
    hd = {"Date": D, "Age": "30"}
    t = 1798200000.0       # D の時刻
    assert P.current_age(hd, t, t + 2, t + 2) == 32, "Age＋行き帰りの時間"
    assert P.current_age(hd, t, t + 2, t + 12) == 42, "しまってからの時間を足す"
    assert P.current_age({"Date": D}, t + 100, t + 100, t + 100) == 100, "Date から見た年齢のほうが大きければ、そちら"


def test_4_しまってよいか():
    P = load("cachepolicy")
    ok = {"Cache-Control": "max-age=60"}
    assert P.storable("GET", {}, 200, ok)
    assert not P.storable("POST", {}, 200, ok)
    assert not P.storable("GET", {}, 200, {"Cache-Control": "no-store"})
    assert not P.storable("GET", {"Cache-Control": "no-store"}, 200, ok)
    assert not P.storable("GET", {}, 200, {"Cache-Control": "private, max-age=60"})
    assert P.storable("GET", {}, 200, {"Cache-Control": "private, max-age=60"}, shared=False)
    assert not P.storable("GET", {"Authorization": "Bearer x"}, 200, ok)
    assert P.storable("GET", {"Authorization": "Bearer x"}, 200, {"Cache-Control": "public, max-age=60"})
    assert not P.storable("GET", {}, 500, {}), "500 は、明示がなければしまわない"
    assert P.storable("GET", {}, 404, {}), "404 は経験則でしまってよい"
    assert P.needs_validation({"Cache-Control": "no-cache"}) and not P.needs_validation(ok)


def test_5_VaryとETag():
    P = load("cachepolicy")
    assert P.vary_key({"Accept-Encoding": "gzip"}, {}) == ()
    assert P.vary_key({"accept-encoding": " gzip ", "X-User": "a"}, {"Vary": "X-User, Accept-Encoding"}) == (
        ("accept-encoding", "gzip"), ("x-user", "a"))
    assert P.vary_key({}, {"Vary": "Accept-Language"}) == (("accept-language", ""),)
    assert P.vary_key({}, {"Vary": "*"}) is None
    assert P.conditional_headers({"ETag": '"a1"', "Last-Modified": D}) == {"If-None-Match": '"a1"', "If-Modified-Since": D}
    assert P.conditional_headers({}) == {}
    assert P.etag_match('W/"6b35"', '"6b35"') and not P.etag_match('"a"', '"b"') and not P.etag_match(None, '"a"')
