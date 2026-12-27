"""A01-ARCH-009-H1 のチェック内容。"""

import json

import pytest
from helpers import TARGET, load


def _data():
    f = TARGET / "fixtures"
    return json.loads((f / "nfr.json").read_text(encoding="utf-8")), json.loads((f / "options.json").read_text(encoding="utf-8"))


def test_1_直列と並列():
    c = load("compare")
    assert c.availability(0.99) == 0.99
    assert abs(c.availability({"series": [0.99, 0.99]}) - 0.9801) < 1e-12
    assert abs(c.availability({"parallel": [0.99, 0.99]}) - 0.9999) < 1e-12
    assert abs(c.availability({"series": [0.999, {"parallel": [0.9, 0.9]}]}) - 0.999 * 0.99) < 1e-12
    with pytest.raises(ValueError):
        c.availability({"both": [0.9]})


def test_2_要件を確かめる():
    c = load("compare")
    nfr, data = _data()
    o = data["options"]
    assert c.check(o["A 1台のDBにまとめる"], nfr) == ["処理できる数"], "1,245 × 1.3 件に届かない"
    assert c.check(o["B キュー＋Saga＋キャッシュ"], nfr) == []
    assert c.check(o["D 3地域でRaft（強い一貫性）"], nfr) == ["p99", "費用"]
    assert c.check(o["E 店ごとに売ってあとで合わせる"], nfr) == ["売りすぎ"]


def test_3_重みの点():
    c = load("compare")
    opts = {"x": {"scores": {"a": 5, "b": 1}}, "y": {"scores": {"a": 2, "b": 4}}}
    r = c.score(opts, {"a": 2, "b": 2})
    assert r[0][0] == "x" and abs(r[0][1] - 3.0) < 1e-12 and abs(r[1][1] - 3.0) < 1e-12, "同じ点なら名前の順"
    r = c.score(opts, {"a": 1, "b": 3})
    assert r[0] == ("y", 3.5)


def test_4_要件で絞ってから比べる():
    c = load("compare")
    nfr, data = _data()
    pick, ranking, rejected = c.decide(data["options"], nfr, data["weights"])
    assert pick == "B キュー＋Saga＋キャッシュ"
    assert [n for n, _ in ranking] == ["B キュー＋Saga＋キャッシュ", "C 大きいDB＋読み取りの複製"]
    assert set(rejected) == {"A 1台のDBにまとめる", "D 3地域でRaft（強い一貫性）", "E 店ごとに売ってあとで合わせる"}


def test_5_重みの変化():
    c = load("compare")
    nfr, data = _data()
    o, w = data["options"], data["weights"]
    b, cc = o["B キュー＋Saga＋キャッシュ"], o["C 大きいDB＋読み取りの複製"]
    assert abs(c.flip_weight(b, cc, w, "運用の楽さ") - 0.3913) < 1e-3
    assert c.flip_weight(b, cc, w, "変えやすさ") is None
    x, y = {"scores": {"a": 5, "b": 1}}, {"scores": {"a": 1, "b": 5}}
    assert abs(c.flip_weight(x, y, {"a": 1, "b": 1}, "a") - 0.5) < 1e-12
