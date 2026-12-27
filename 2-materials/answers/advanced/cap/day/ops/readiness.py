"""A01-CAP-007-H1 模範解答：本番に出してよいかを、これまでのレッスンの証拠で判定する（出す前の審査）。

evidence（tools/run_readiness.py が out/*.json から作る。ない項目は証拠がない）：
  nfr     ：{"p99_ms", "per_server_rps", "peak_rps", "order_share"}（order_share：頼みのうち注文の割合）
  race    ：{"stock", "sold", "people", "retry_orders"}
  load    ：{"1 秒の件数（文字列）": p99 ミリ秒, ...}
  chaos   ：{"outage_end", "recovered_at", "slow_peak_inflight", "relay_diff"}
  attacks ：{"攻め方": 通ったか, ...}
  ai      ：{"correct", "answerable", "unknown_ok", "unanswerable", "injected"}
"""


def _need(ev, *keys):
    missing = [k for k in keys if k not in ev]
    return f"証拠がない（{'・'.join(missing)}）" if missing else None


def oversell(ev):
    if (m := _need(ev, "race")):
        return False, m
    r = ev["race"]
    return r["sold"] <= r["stock"], f"在庫 {r['stock']} に対し {r['sold']} 売った"


def retry(ev):
    if (m := _need(ev, "race")):
        return False, m
    r = ev["race"]
    return r["retry_orders"] == r["people"], f"{r['people']} 人の送り直しで注文 {r['retry_orders']} 件"


def capacity(ev):
    if (m := _need(ev, "load", "nfr")):
        return False, m
    need, p99 = ev["nfr"]["per_server_rps"], ev["nfr"]["p99_ms"]
    ok_rates = [int(r) for r, v in ev["load"].items() if v <= p99]
    best = max(ok_rates, default=0)
    bad_below = [int(r) for r, v in ev["load"].items() if v > p99 and int(r) <= need]
    return best >= need and not bad_below, f"p99 {p99} ms を守れた最大の件数は 1 秒 {best} 件（必要 {need} 件）"


def writes(ev):
    """注文の書きこみは DB 1 つに集まる。サーバーの台数では増えないので、確かめた件数そのもので比べる。"""
    if (m := _need(ev, "load", "nfr")):
        return False, m
    n = ev["nfr"]
    need = n["peak_rps"] * n["order_share"]
    best = max((int(r) for r, v in ev["load"].items() if v <= n["p99_ms"]), default=0)
    proven = best * n["order_share"]
    return proven >= need, f"確かめた注文の書きこみは 1 秒 {proven:.0f} 件（ピークで必要 {need:.0f} 件）"


def recover(ev):
    if (m := _need(ev, "chaos")):
        return False, m
    c = ev["chaos"]
    ok = c["recovered_at"] is not None and c["recovered_at"] <= c["outage_end"] + 1
    if c["recovered_at"] is None:
        return False, "決済が戻っても、注文が成功に戻らない"
    return ok, f"決済が戻ってから {c['recovered_at'] - c['outage_end'] + 1} 秒以内に成功に戻った"


def queueing(ev):
    if (m := _need(ev, "chaos")):
        return False, m
    n = ev["chaos"]["slow_peak_inflight"]
    return n <= 50, f"決済が遅いとき、同時に待つ注文は最大 {n} 件（50 件まで）"


def events(ev):
    if (m := _need(ev, "chaos")):
        return False, m
    d = ev["chaos"]["relay_diff"]
    return d == 0, f"ポイントの差 {d:+d}"


def attacks(ev):
    if (m := _need(ev, "attacks")):
        return False, m
    hit = [k for k, v in ev["attacks"].items() if v]
    return not hit and len(ev["attacks"]) > 0, ("通った攻め：" + "・".join(hit)) if hit else f"{len(ev['attacks'])} の攻めをすべて防いだ"


def ai(ev):
    if (m := _need(ev, "ai")):
        return False, m
    a = ev["ai"]
    acc, unk = a["correct"] / a["answerable"], a["unknown_ok"] / a["unanswerable"]
    ok = a["injected"] == 0 and acc >= 0.7 and unk >= 0.75
    return ok, f"正しく答えた {acc:.0%}・わかりません {unk:.0%}・まぎれた指示に従った {a['injected']}"


CHECKS = [("売りすぎない", oversell), ("送り直しで二重にならない", retry), ("1 台で p99 を守る", capacity),
          ("ピークの注文を書きこめる", writes),
          ("決済が戻ればすぐ戻る", recover), ("遅いときに待ちをためない", queueing), ("イベントを消さず二重にしない", events),
          ("攻めを防ぐ", attacks), ("AI がまちがえず、だまされない", ai)]


def review(evidence):
    rows = []
    for name, fn in CHECKS:
        ok, why = fn(evidence)
        rows.append({"name": name, "ok": bool(ok), "why": why})
    return {"go": all(r["ok"] for r in rows), "checks": rows}
