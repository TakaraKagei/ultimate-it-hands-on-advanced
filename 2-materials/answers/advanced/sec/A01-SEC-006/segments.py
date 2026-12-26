"""A01-SEC-006-H2 の模範解答：ネットワークの分け方から、届く範囲と、乗っ取られたときの広がりを計算する。"""

from collections import Counter


def reachable(topology, node):
    """node と同じネットワークに1つでもいるノード（node 自身は除く）。名前の順のリスト。"""
    mine = set(topology[node])
    return sorted(n for n, nets in topology.items() if n != node and mine & set(nets))


def blast_radius(topology, start, trusts):
    """start が乗っ取られたとき、横に広がって乗っ取られるノード（start を含む）を名前の順に。
    trusts[ノード] が "network"（届けば信じる）のノードは、乗っ取られたノードから届くと乗っ取られる。
    それ以外（"identity" など）は乗っ取られない。広がった先から、さらに広がる。"""
    done, todo = {start}, [start]
    while todo:
        cur = todo.pop()
        for n in reachable(topology, cur):
            if n not in done and trusts.get(n) == "network":
                done.add(n)
                todo.append(n)
    return sorted(done)


def compare_scan(topology, start, scan):
    """実験の scan（{ホスト: "open" など}）と、reachable の予想を比べる。
    {"match": 全部合うか, "unexpected_open": 予想外に開いていた, "unexpected_closed": 届くはずなのに開いていない}。"""
    expect = set(reachable(topology, start))
    opened = {h for h, v in scan.items() if v == "open"}
    return {"match": opened == expect & set(scan), "unexpected_open": sorted(opened - expect),
            "unexpected_closed": sorted((expect & set(scan)) - opened)}


def summarize(log):
    """入口の記録（[{"user", "resource", "status", "reason"}]）を
    {"allowed": 数, "denied": 数, "by_reason": {理由: 数}（理由の名前の順）, "by_user": {人: 断られた数}（名前の順。None は "（不明）"）}。"""
    by_reason = Counter(e["reason"] for e in log)
    denied = Counter(e["user"] or "（不明）" for e in log if e["status"] != 200)
    return {"allowed": sum(e["status"] == 200 for e in log), "denied": sum(e["status"] != 200 for e in log),
            "by_reason": dict(sorted(by_reason.items())), "by_user": dict(sorted(denied.items()))}
