"""A01-WEB-002-H2 のチェック内容。時計と本店は、テストの中のまね。"""

from email.utils import formatdate

from helpers import load

T = 1798200000.0     # Fri, 25 Dec 2026 12:00:00 GMT


class Origin:
    def __init__(self, cc, clock, etag='"v1"', vary=None):
        self.cc, self.clock, self.etag, self.vary, self.calls = cc, clock, etag, vary, []
        self.body = b"menu-v1"

    def __call__(self, path, headers):
        self.calls.append((path, dict(headers)))
        hd = {"Date": formatdate(self.clock(), usegmt=True), "ETag": self.etag}
        if self.cc:
            hd["Cache-Control"] = self.cc
        if self.vary:
            hd["Vary"] = self.vary
        if headers.get("If-None-Match") == self.etag:
            return 304, hd, b""
        user = headers.get("X-User", "")
        return 200, hd, self.body + user.encode()


class Clock:
    def __init__(self):
        self.t = T

    def __call__(self):
        return self.t


def test_1_しまって使う():
    load("cachepolicy")
    E = load("edgecache")
    c = Clock()
    o = Origin("max-age=10", c)
    e = E.Edge(o, clock=c)
    s, hd, body, out = e.get("/menu.json")
    assert (s, body, out, hd["X-Cache"]) == (200, b"menu-v1", "MISS", "MISS")
    c.t += 4
    s, hd, body, out = e.get("/menu.json")
    assert out == "HIT" and hd["Age"] == "4" and len(o.calls) == 1
    assert e.stats["HIT"] == 1 and e.stats["MISS"] == 1 and e.stats["origin_requests"] == 1


def test_2_古くなったら確かめる():
    load("cachepolicy")
    E = load("edgecache")
    c = Clock()
    o = Origin("max-age=10", c)
    e = E.Edge(o, clock=c)
    e.get("/menu.json")
    c.t += 11
    s, hd, body, out = e.get("/menu.json")
    assert out == "REVALIDATED" and body == b"menu-v1" and s == 200
    assert o.calls[-1][1].get("If-None-Match") == '"v1"'
    c.t += 5
    assert e.get("/menu.json")[3] == "HIT", "確かめたあとは、また10秒新しい"
    o.etag, o.body = '"v2"', b"menu-v2"
    c.t += 6
    s, hd, body, out = e.get("/menu.json")
    assert out == "EXPIRED" and body == b"menu-v2"


def test_3_nocacheとnostore():
    load("cachepolicy")
    E = load("edgecache")
    c = Clock()
    o = Origin("no-cache", c)
    e = E.Edge(o, clock=c)
    e.get("/a")
    assert e.get("/a")[3] == "REVALIDATED", "no-cache は毎回確かめる"
    o2 = Origin("no-store", c)
    e2 = E.Edge(o2, clock=c)
    assert e2.get("/a")[3] == "BYPASS" and e2.get("/a")[3] == "BYPASS" and len(o2.calls) == 2
    o3 = Origin("private, max-age=60", c)
    e3 = E.Edge(o3, clock=c)
    assert e3.get("/me", {"X-User": "a"})[3] == "BYPASS"
    assert e3.get("/me", {"X-User": "b"})[2] == b"menu-v1b", "private はしまわないので、ほかの人のものは返らない"


def test_4_Vary():
    load("cachepolicy")
    E = load("edgecache")
    c = Clock()
    o = Origin("max-age=60", c, vary="X-User")
    e = E.Edge(o, clock=c)
    assert e.get("/me", {"X-User": "a"})[2] == b"menu-v1a"
    assert e.get("/me", {"X-User": "b"})[2] == b"menu-v1b"
    s, hd, body, out = e.get("/me", {"X-User": "a"})
    assert out == "HIT" and body == b"menu-v1a"
    o2 = Origin("max-age=60", c, vary="*")
    e2 = E.Edge(o2, clock=c)
    e2.get("/x")
    assert e2.get("/x")[3] == "BYPASS", "Vary: * は使い回せない"


def test_5_古くても返して裏で取り直す():
    load("cachepolicy")
    E = load("edgecache")
    c = Clock()
    o = Origin("max-age=10, stale-while-revalidate=20", c)
    e = E.Edge(o, clock=c)
    e.get("/m")
    c.t += 15
    s, hd, body, out = e.get("/m")
    assert out == "STALE" and len(o.calls) == 1, "待たせずに古いものを返す"
    assert e.refresh() == 1 and len(o.calls) == 2
    assert e.get("/m")[3] == "HIT"
    c.t += 40
    assert e.get("/m")[3] == "REVALIDATED", "古くてよい時間も過ぎたら、待って確かめる"


def test_6_消す():
    load("cachepolicy")
    E = load("edgecache")
    c = Clock()
    o = Origin("max-age=60", c)
    e = E.Edge(o, clock=c)
    e.get("/m")
    assert e.purge("/m") and not e.purge("/m")
    assert e.get("/m")[3] == "MISS"
