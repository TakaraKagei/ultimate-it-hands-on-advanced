"""A01-VIRT-004-H2 の模範解答：レプリカセットの調整・ローリングアップデートの計画・やり直しの待ち時間。"""

import math

from apiserver import match


def reconcile(rs, pods):
    """1回ぶんの調整で何をするか。

    rs：{"name", "replicas", "selector"}
    pods：[{"name", "labels", "owner"（None かレプリカセットの名前）, "phase"（Pending/Running）, "node", "created", "deleting"}]
    返す：{"adopt": [名前], "create": 数, "delete": [名前]}
    - 持ち主のいない（owner が None）Pod で、セレクタに合うものは引き取る（adopt）
    - ほかの持ち主の Pod と、消している途中（deleting）の Pod は数えない
    - 多すぎれば消す。消す順番：Pending → 自分の Pod が多いノードの Pod → 新しい Pod（created が大きい）→ 名前
    """
    mine, adopt = [], []
    for p in pods:
        if p.get("deleting"):
            continue
        if p.get("owner") == rs["name"]:
            mine.append(p)
        elif p.get("owner") is None and match(rs["selector"], p.get("labels")):
            mine.append(p)
            adopt.append(p["name"])
    diff = rs["replicas"] - len(mine)
    delete = []
    if diff < 0:
        per_node = {}
        for p in mine:
            per_node[p.get("node")] = per_node.get(p.get("node"), 0) + 1
        rank = sorted(mine, key=lambda p: (p.get("phase") != "Pending", -per_node[p.get("node")], -p.get("created", 0), p["name"]))
        delete = [p["name"] for p in rank[:-diff]]
    return {"adopt": sorted(adopt), "create": max(diff, 0), "delete": delete}


def resolve(value, desired, up):
    """"25%" や 1 を、台数に直す。割合は maxSurge なら切り上げ（up=True）、maxUnavailable なら切り捨て。"""
    if isinstance(value, str) and value.endswith("%"):
        x = desired * int(value[:-1]) / 100
        return math.ceil(x) if up else math.floor(x)
    return int(value)


def rollout_plan(desired, max_surge="25%", max_unavailable="25%"):
    """古い版 desired 台から、新しい版 desired 台へ替える手順。各手順のあとの (古い台数, 新しい台数) のリスト。
    最初の (desired, 0) を入れる。新しい Pod は作ったらすぐ準備ができるとする。
    毎回、まず新しい版を増やせるだけ増やし（合計 ≤ desired + surge）、次に古い版を減らせるだけ減らす（合計 ≥ desired − unavailable）。
    surge と unavailable がどちらも 0 なら ValueError。"""
    surge, unav = resolve(max_surge, desired, True), resolve(max_unavailable, desired, False)
    if surge == 0 and unav == 0:
        raise ValueError("maxSurge と maxUnavailable を両方 0 にはできない")
    old, new, steps = desired, 0, [(desired, 0)]
    while (old, new) != (0, desired):
        up = min(desired - new, desired + surge - (old + new))
        if up > 0:
            new += up
            steps.append((old, new))
        down = min(old, old + new - (desired - unav))
        if down > 0:
            old -= down
            steps.append((old, new))
    return steps


def backoff(restarts, base=10, cap=300):
    """restarts 回目のやり直しの前に待つ秒数：10・20・40… と倍にし、300 で止める。restarts が 0 なら 0。"""
    if restarts <= 0:
        return 0
    return min(base * 2 ** (restarts - 1), cap)


def crash_timeline(n, run_seconds=0):
    """毎回 run_seconds 秒動いて落ちるコンテナが、n 回目に起動する時刻のリスト（1回目は 0）。"""
    t, out = 0, []
    for i in range(n):
        if i:
            t += run_seconds + backoff(i)
        out.append(t)
    return out
