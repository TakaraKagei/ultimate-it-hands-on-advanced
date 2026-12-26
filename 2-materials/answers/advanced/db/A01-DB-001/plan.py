"""PostgreSQL の実行計画（EXPLAIN (ANALYZE, FORMAT JSON)）を読む（A01-DB-001-H1 の模範解答）。"""

import json
from pathlib import Path

PARALLEL_TOP = ("Gather", "Gather Merge")


def load(path):
    """JSON のファイルから、いちばん外の辞書（"Plan" と "Execution Time" を持つ）を返す。"""
    return json.loads(Path(path).read_text(encoding="utf-8"))[0]


def nodes(top):
    """計画の節を、上から順（親が先）に並べた辞書のリスト。"""
    out = []

    def visit(n, depth, parent, procs):
        i = len(out)
        total = n["Actual Total Time"] * n["Actual Loops"] / procs
        item = {"id": i, "depth": depth, "parent": parent, "type": n["Node Type"],
                "relation": n.get("Relation Name") or n.get("Index Name"), "est_rows": n["Plan Rows"], "rows": n["Actual Rows"],
                "loops": n["Actual Loops"], "total_ms": total, "self_ms": 0.0, "raw": n}
        out.append(item)
        child_procs = n.get("Workers Launched", 0) + 1 if n["Node Type"] in PARALLEL_TOP else procs
        children = [visit(c, depth + 1, i, child_procs) for c in n.get("Plans", [])]
        item["self_ms"] = max(0.0, total - sum(out[c]["total_ms"] for c in children))
        return i

    visit(top["Plan"], 0, None, 1)
    return out


def misestimate(node):
    """見積もりの行の数と、実際の行の数（どちらも1回あたり）の、大きいほうを小さいほうで割った値。"""
    e, a = node["est_rows"], node["rows"]
    lo, hi = min(e, a), max(e, a)
    return 1.0 if hi == 0 else hi / max(lo, 1)


def hottest(top, n=3):
    """自分の時間（self_ms）の大きい順に n 個。"""
    return sorted(nodes(top), key=lambda x: (-x["self_ms"], x["id"]))[:n]


def num(x):
    """行の数を読みやすく：整数なら 1,280,000、端数があれば 125.67。"""
    return f"{x:,.0f}" if x == int(x) else f"{x:,.2f}"


def label(node):
    return node["type"] + (f" on {node['relation']}" if node["relation"] else "")


def render(top):
    """1つの節を1行にした木の形の文字列。自分の時間がいちばん大きい節の行頭に ★ を付ける。"""
    ns = nodes(top)
    hot = hottest(top, 1)[0]["id"]
    lines = []
    for n in ns:
        loops = f" ×{n['loops']}" if n["loops"] > 1 else ""
        mark = "★" if n["id"] == hot else " "
        lines.append(f"{mark}{'  ' * n['depth']}{label(n)}  自分 {n['self_ms']:.1f} ms"
                     f"  行 {num(n['est_rows'])}→{num(n['rows'])}{loops}")
    lines.append(f"  合計 {top['Execution Time']:.1f} ms")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    print(render(load(sys.argv[1])))
