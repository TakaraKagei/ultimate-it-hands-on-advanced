"""A01-OPS-003-H1 のチェック内容。"""

import json
import math

from helpers import TARGET, load

FIX = TARGET / "fixtures"
COARSE = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
SLO = [0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.45, 0.6, 1.0, 2.5]


def values():
    return [json.loads(x)["ms"] / 1000 for x in (FIX / "latency.jsonl").read_text(encoding="utf-8").splitlines()]


def test_1_読む():
    h = load("histogram")
    m = h.parse_metrics((FIX / "metrics-c.txt").read_text(encoding="utf-8"), "menu_request_seconds")
    assert m["count"] == 571 and m["buckets"][-1] == (math.inf, 571) and m["buckets"][0] == (0.01, 0)
    s = h.parse_metrics((FIX / "metrics-c.txt").read_text(encoding="utf-8"), "menu_request_summary_seconds")
    assert s["quantiles"][0.99] == 0.699095 and s["buckets"] == []


def test_2_見積もりの決まり():
    h = load("histogram")
    b = [(0.1, 50), (0.2, 90), (0.3, 100), (math.inf, 100)]
    assert abs(h.quantile(0.5, b) - 0.1) < 1e-12 and abs(h.quantile(0.7, b) - 0.15) < 1e-12
    assert abs(h.quantile(0.25, b) - 0.05) < 1e-12, "いちばん下のバケツの下の端は 0"
    assert h.quantile(0.99, [(0.1, 50), (0.2, 90), (math.inf, 100)]) == 0.2, "+Inf に入ったら 2 番目に上の区切り"
    assert h.exact_quantile([5, 1, 3, 2, 4], 0.5) == 3
    try:
        h.merge([(0.1, 1), (math.inf, 2)], [(0.2, 1), (math.inf, 2)])
        assert False, "区切りが違えばエラーにする"
    except ValueError:
        pass


def test_3_平均した_p99_はうそ():
    h = load("histogram")
    s = [h.parse_metrics((FIX / f"metrics-{k}.txt").read_text(encoding="utf-8"), "menu_request_summary_seconds") for k in "abc"]
    avg = sum(x["quantiles"][0.99] for x in s) / 3
    v = values()
    assert round(h.exact_quantile(v, 0.99) * 1000, 1) == 123.8 and round(avg * 1000, 1) == 303.1
    m = [h.parse_metrics((FIX / f"metrics-{k}.txt").read_text(encoding="utf-8"), "menu_request_seconds") for k in "abc"]
    mg = h.merge(*[x["buckets"] for x in m])
    assert mg[-1] == (math.inf, 6000) and round(h.quantile(0.99, mg) * 1000, 1) == 201.2


def test_4_区切りの選び方():
    h = load("histogram")
    v = values()
    c, s = h.from_values(v, COARSE), h.from_values(v, SLO)
    assert round(h.quantile(0.99, c) * 1000, 1) == 204.1 and round(h.quantile(0.99, s) * 1000, 1) == 137.3
    fc, exact_c = h.fraction_le(c, 0.3)
    fs, exact_s = h.fraction_le(s, 0.3)
    assert not exact_c and exact_s and abs(fs - 0.9943333333) < 1e-6 and abs(fc - fs) > 3e-4
