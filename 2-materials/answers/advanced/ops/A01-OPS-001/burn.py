"""A01-OPS-001-H2 の模範解答：バーンレートで知らせる決まりを、30 日分のデータで試して比べる。"""

import csv
from pathlib import Path


def load_month(path):
    """month.csv を [(total, bad)]（分の順）に。"""
    with open(path, encoding="utf-8") as f:
        return [(int(r["total"]), int(r["bad"])) for r in csv.DictReader(f)]


def burn_rate(total, bad, slo):
    """バーンレート ＝ 失敗の割合 ÷ (1 − SLO)。total が 0 なら 0。"""
    return (bad / total) / (1 - slo) if total else 0.0


def rolling(series, minutes):
    """各分で、その分までの minutes 分の (total, bad) の合計（始めのほうは、あるだけ）。"""
    t = b = 0
    out = []
    for i, (tt, bb) in enumerate(series):
        t += tt
        b += bb
        if i >= minutes:
            t -= series[i - minutes][0]
            b -= series[i - minutes][1]
        out.append((t, b))
    return out


def firing(series, rule, slo):
    """各分で、知らせが鳴っているか（True/False のリスト）。
    rule：{"long": 分, "factor": バーンレート, "short": 分 か None}。long の窓のバーンレートが factor 以上で、
    short があれば short の窓も factor 以上なら鳴る。"""
    lw = rolling(series, rule["long"])
    sw = rolling(series, rule["short"]) if rule.get("short") else None
    return [burn_rate(*lw[i], slo) >= rule["factor"] and (sw is None or burn_rate(*sw[i], slo) >= rule["factor"])
            for i in range(len(series))]


def episodes(flags):
    """続けて鳴っている分をまとめて [(始まり, 終わり)]（終わりは、最後に鳴っていた分 + 1）。"""
    out, start = [], None
    for i, f in enumerate(flags + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i))
            start = None
    return out


def score(eps, incidents):
    """{"detected": {障害の名前: 気づくまでの分 か None}, "reset": {名前: 直ってから鳴りやむまでの分 か None},
        "false": 障害と重ならない知らせの数}。気づくまで ＝ 障害の間か後に始まった（か鳴り続けている）最初の知らせで、障害の始まりから。"""
    det, reset, used = {}, {}, set()
    for inc in incidents:
        s, e = inc["start"], inc["start"] + inc["minutes"]
        hit = [(a, b) for a, b in eps if a < e + 60 and b > s]
        det[inc["name"]] = max(0, hit[0][0] - s) if hit else None
        reset[inc["name"]] = max(0, max(b for a, b in hit) - e) if hit else None
        used |= set(hit)
    return {"detected": det, "reset": reset, "false": len([x for x in eps if x not in used])}
