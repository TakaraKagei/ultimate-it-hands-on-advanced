"""A01-CLOUD-004-H2 の模範解答：リージョンをまたぐ複製の、確定の時間・失う量・戻る時間を見積もり、案を選ぶ。

根拠（PostgreSQL の文書）：同期の複製では、書きこみの確定は、複製からの確認を待つ。非同期では、切りかえのときに、
確定したのに複製されていない取引を失うことがあり、その量は複製の遅れに比例する。
"""

import math


def commit_ms(mode, local_ms, rtt_ms):
    """"async" は手元だけ、"sync" は手元 + 往復。"""
    if mode == "async":
        return local_ms
    if mode == "sync":
        return local_ms + rtt_ms
    raise ValueError(mode)


def tps_per_conn(ms):
    """1つの接続で、1秒に確定できる数（順番に1件ずつ）。"""
    return 1000 / ms


def expected_loss(tps, lag_ms):
    """非同期で、主が突然止まったときに失う確定の数の見込み（切り上げ）。"""
    return math.ceil(tps * lag_ms / 1000)


def rto_s(detect_s, promote_s, dns_ttl_s, warmup_s=0):
    """止まってから、お客さんがまた注文できるまで：気づく + 昇格 + 名前の切りかえ（TTL）+ 台を増やす。"""
    return detect_s + promote_s + dns_ttl_s + warmup_s


def predict(m):
    """実験の記録 m から、同期の確定の時間と、非同期で失う数を予想する。小数 1 けた・整数。
    往復の時間は、遠い DB へ SELECT 1 を送って測った値（ping_far_ms）を使う。"""
    rtt = m["ping_far_ms"]
    return {"sync_commit_ms": round(commit_ms("sync", m["async_commit_ms"], rtt), 1),
            "async_loss": expected_loss(m["async_c4_tps"], m["replay_lag_ms_after"])}


def choose(options, req):
    """要件（rpo_s・rto_s・commit_budget_ms）を全部満たす案の名前を、費用の安い順（同じなら名前の順）に。"""
    ok = [o for o in options if o["rpo_s"] <= req["rpo_s"] and o["rto_s"] <= req["rto_s"]
          and o["commit_extra_ms"] <= req["commit_budget_ms"]]
    return [o["name"] for o in sorted(ok, key=lambda o: (o["monthly_yen"], o["name"]))]


def why_not(option, req):
    """満たさない要件の名前のリスト（rpo・rto・commit の順）。"""
    out = []
    if option["rpo_s"] > req["rpo_s"]:
        out.append("rpo")
    if option["rto_s"] > req["rto_s"]:
        out.append("rto")
    if option["commit_extra_ms"] > req["commit_budget_ms"]:
        out.append("commit")
    return out
