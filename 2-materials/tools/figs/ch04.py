"""04章の図を作る。 python 2-materials/tools/figs/ch04.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/04-prog/img"
ANS = ROOT / "2-materials/answers/advanced/prog"


# ---------------------------------------------------------------- 001 プロファイリング
def l001():
    d = json.loads((ANS / "A01-PROG-001/experiment/profile.json").read_text(encoding="utf-8"))

    # 1. 2つの測り方（figlib）
    f = Fig(980, 395, "2つの測り方：全部の出入りを記録するか、ときどき「今どこ？」と見るか")
    f.text(30, 75, "決定的（cProfile）", size=13.5, anchor="start", weight="bold")
    f.text(30, 97, "関数に入る・出るたびに、時計を見て記録する", size=11, anchor="start", color=C.GRAY_D)
    x = 330
    calls = [("build", 0, 600), ("find_item", 1, 60), ("parse_day", 1, 40), ("find_item", 1, 60), ("parse_day", 1, 40),
             ("find_item", 1, 60), ("parse_day", 1, 40)]
    f.box(330, 60, 600, 24, "build", fill=C.TEAL_L, stroke=C.TEAL, size=10.5)
    xx = 340
    for name, depth, w in calls[1:]:
        f.box(xx, 88, w, 22, "", fill=C.MUSTARD_L if name == "find_item" else C.CORAL_L, stroke=C.GRAY_D)
        f.line(xx, 116, xx, 124, color=C.INK)
        f.line(xx + w, 116, xx + w, 124, color=C.INK)
        xx += w + 22
    f.text(630, 140, "｜＝記録（呼び出しのたびに手間がかかる。小さな関数が多いほど重くなる）", size=10.5)
    f.text(30, 205, "サンプリング（自作・Tachyon・py-spy）", size=13.5, anchor="start", weight="bold")
    f.text(30, 227, "決まった間隔で、呼び出しの積み重ねをのぞく", size=11, anchor="start", color=C.GRAY_D)
    f.box(330, 190, 600, 24, "build", fill=C.TEAL_L, stroke=C.TEAL, size=10.5)
    xx = 340
    for name, depth, w in calls[1:]:
        f.box(xx, 218, w, 22, "", fill=C.MUSTARD_L if name == "find_item" else C.CORAL_L, stroke=C.GRAY_D)
        xx += w + 22
    for t in range(345, 930, 25):
        f.arrow(t, 262, t, 246, color=C.INK, sw=1)
    f.text(630, 282, "↑＝SIGPROF のたびに積み重ねを1つ数える。回数の割合＝時間の割合の見積もり", size=10.5)
    f.note(30, 305, 900, 30, "cProfile：呼び出しの回数と時間が細かく出るが、記録の手間で遅くなる", size=11.5)
    f.note(30, 345, 900, 30, "サンプリング：手間は小さいが、値は数えた回数からの見積もり。短い関数は見落とすこともある", size=11.5)
    f.save(OUT / "prof-ways.svg", "cProfileは関数の出入りのたびに記録し、サンプリングは決まった間隔で呼び出しの積み重ねをのぞいて数えることを、同じ処理の時間の線で比べた図")

    # 2. 見え方のちがい（matplotlib）
    plt = mpl_setup()
    cp = dict(d["cprofile_top"])
    sp = {k: s for k, s, _ in d["sampler"][0]["top"]}
    strp_c = sum(cp.get(k, 0) for k in ("_strptime", "_strptime_datetime_datetime", "<built-in method strptime>"))
    groups = [("find_item", cp.get("find_item", 0), sp.get("find_item", 0)),
              ("strptime の中", strp_c, sp.get("_strptime", 0) + sp.get("_strptime_datetime_datetime", 0)),
              ("money", cp.get("money", 0), sp.get("money", 0))]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.3), gridspec_kw={"width_ratios": [1.5, 1]})
    import numpy as np
    x = np.arange(len(groups))
    a1.bar(x - 0.18, [g[1] * 100 for g in groups], 0.36, color=C.CORAL, label="cProfile（tottime の割合）")
    a1.bar(x + 0.18, [g[2] * 100 for g in groups], 0.36, color=C.TEAL, label="サンプリング（自分の回数の割合）")
    for i, g in enumerate(groups):
        a1.text(i - 0.18, g[1] * 100 + 1.5, f"{g[1] * 100:.0f}%", ha="center", fontsize=8.5)
        a1.text(i + 0.18, g[2] * 100 + 1.5, f"{g[2] * 100:.0f}%", ha="center", fontsize=8.5)
    a1.set_xticks(x, [g[0] for g in groups])
    a1.set_ylim(0, 80)
    a1.legend(fontsize=8, frameon=False)
    a1.set_title("同じ処理でも、測り方で割合が変わる", loc="left", fontsize=10)
    vals = [d["plain"][0], d["cprofile_s"], d["sampler"][0]["s"]]
    a2.bar(range(3), vals, color=[C.GRAY, C.CORAL, C.TEAL])
    for i, v in enumerate(vals):
        a2.text(i, v + 0.05, f"{v:.2f}秒", ha="center", fontsize=8.5)
    a2.set_xticks(range(3), ["そのまま", "cProfile", "サンプリング\n(1ミリ秒)"])
    a2.set_ylim(0, 3.3)
    a2.set_title(f"かかった時間（{d['rows'] // 10000}万行）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "prof-compare.svg")

    # 3. フレームグラフ（matplotlib）
    sys.path.insert(0, str(ANS / "A01-PROG-001"))
    import flame
    rects = flame.layout(flame.parse_folded(d["folded_1ms"]))
    total = sum(r["width"] for r in rects if r["depth"] == 0)
    fig, ax = plt.subplots(figsize=(10, 3.2))
    palette = [C.CORAL_L, C.MUSTARD_L, C.TEAL_L]
    for r in rects:
        col = C.CORAL if r["name"] == "find_item" else palette[r["depth"] % 3]
        ax.add_patch(plt.Rectangle((r["x"] / total, r["depth"]), r["width"] / total, 0.92, facecolor=col,
                                   edgecolor=C.WHITE, lw=1))
        if r["width"] / total > 0.06:
            ax.text(r["x"] / total + 0.004, r["depth"] + 0.46, f"{r['name']} {100 * r['width'] / total:.0f}%",
                    va="center", fontsize=8.5)
    depth = max(r["depth"] for r in rects) + 1
    ax.set_xlim(0, 1)
    ax.set_ylim(0, depth)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.set_xlabel("横幅＝サンプルの数の割合（左右の並びは名前の順で、時間の流れではない）")
    ax.set_title("自作のプロファイラで取ったフレームグラフ（下が外側の関数）", loc="left", fontsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    mpl_save(fig, OUT / "prof-flame.svg")



# ---------------------------------------------------------------- 002 メモリの使われ方
def l002():
    d = json.loads((ANS / "A01-PROG-002/experiment/memory.json").read_text(encoding="utf-8"))

    # 1. 参照の数え方と循環（figlib）
    f = Fig(980, 400, "参照の数が0になったら、すぐ消える。輪になった参照は、GC が見つけるまで残る")
    f.text(170, 70, "ふつう", size=13, weight="bold")
    f.box(40, 100, 90, 40, "rows", fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True)
    f.box(200, 100, 120, 40, "リスト", fill=C.TEAL_L, stroke=C.TEAL, size=12, sub="参照 1")
    f.arrow(130, 120, 200, 120)
    f.text(180, 175, "del rows → 参照 0 → すぐ消える", size=11, color=C.TEAL)
    f.text(500, 70, "輪になった参照", size=13, weight="bold")
    f.box(400, 100, 90, 40, "members", fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True)
    f.box(540, 100, 110, 40, "Member", fill=C.CORAL_L, stroke=C.CORAL, size=12, sub="参照 2")
    f.box(540, 200, 110, 40, "Visit", fill=C.CORAL_L, stroke=C.CORAL, size=12, sub="参照 1")
    f.arrow(490, 120, 540, 120)
    f.arrow(575, 140, 575, 200, label="visits", label_size=10)
    f.arrow(615, 200, 615, 140, label="member", label_size=10)
    f.text(525, 275, "del members → 参照はまだ 1 → 残る", size=11, color=C.CORAL)
    f.text(525, 297, "GC が「どこからもたどれない輪」を見つけて消す", size=11, color=C.CORAL)
    f.text(830, 70, "弱い参照", size=13, weight="bold")
    f.box(770, 100, 110, 40, "Member", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.box(770, 200, 110, 40, "Visit", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.arrow(805, 140, 805, 200)
    f.arrow(845, 200, 845, 140, dash="5,4", color=C.GRAY_D)
    f.text(825, 275, "weakref は数に入らない", size=11, color=C.TEAL)
    f.text(825, 297, "→ 参照 0 で、すぐ消える", size=11, color=C.TEAL)
    c, w = d["cycle"], d["weak"]
    f.note(40, 330, 900, 50, f"実験（10万件の訪問）：輪のままだと del のあとも {c['after_del_mib']} MiB 残り、gc.collect() で {c['gc_found']:,} 個を見つけて 0 に。"
                              f"弱い参照なら del の直後に {w['after_del_mib']} MiB", size=11)
    f.save(OUT / "mem-refs.svg", "参照の数が0になるとすぐ消えるふつうの場合と、MemberとVisitが互いに参照して輪になり、GCが見つけるまで残る場合と、弱い参照で輪を作らない場合を並べた図")

    # 2. 行の形（matplotlib）
    plt = mpl_setup()
    lay = d["layout_mib"]
    names = {"dict": "dict", "class": "ふつうのクラス", "namedtuple": "namedtuple", "tuple": "tuple",
             "slots": "__slots__ のクラス", "dataclass_slots": "dataclass(slots=True)"}
    keys = list(lay)
    fig, ax = plt.subplots(figsize=(9.5, 3.2))
    ax.barh(range(len(keys)), [lay[k] for k in keys],
            color=[C.CORAL if k == "dict" else C.TEAL if "slots" in k else C.GRAY for k in keys])
    for i, k in enumerate(keys):
        ax.text(lay[k] + 2, i, f"{lay[k]} MiB", va="center", fontsize=8.5)
    ax.set_yticks(range(len(keys)), [names[k] for k in keys], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 215)
    ax.set_xlabel("100万行を持ったときのメモリ（tracemalloc、文字は共有）")
    ax.set_title("同じ4つの値でも、入れ物の形でメモリが2.7倍違う", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "mem-layout.svg")

    # 3. 全部読む・少しずつ読む（matplotlib）
    import re
    def rss(s):
        return float(re.search(r"maxrss ([0-9.]+)", s).group(1))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3), gridspec_kw={"width_ratios": [1.4, 1]})
    vals = [rss(d["run_load_all"]), rss(d["run_stream"])]
    a1.bar([0, 1], vals, color=[C.CORAL, C.TEAL])
    for i, v in enumerate(vals):
        a1.text(i, v + 15, f"{v:.0f} MiB", ha="center", fontsize=9)
    a1.axhline(300, color=C.MUSTARD, ls="--")
    a1.text(1.45, 312, "上限 300MB", fontsize=8.5, ha="right", color=C.GRAY_D)
    a1.set_xticks([0, 1], ["全部読んでから", "少しずつ読む"])
    a1.set_ylim(0, 800)
    a1.set_title("100万行の集計：プロセスが使ったメモリ（maxrss）", loc="left", fontsize=10)
    lim = d["limit"]
    a2.axis("off")
    a2.text(0, 0.8, "メモリの上限 300MB のコンテナで", fontsize=10, weight="bold")
    a2.text(0, 0.55, f"全部読んでから：終了コード {lim['load_all']['exit']}", fontsize=10, color=C.CORAL)
    a2.text(0.05, 0.4, "（docker inspect で OOMKilled＝true。137＝128＋シグナル9）", fontsize=8.5, color=C.GRAY_D)
    a2.text(0, 0.2, f"少しずつ読む：終了コード {lim['stream']['exit']}（最後まで動いた）", fontsize=10, color=C.TEAL)
    fig.tight_layout()
    mpl_save(fig, OUT / "mem-stream.svg")



# ---------------------------------------------------------------- 003 データ構造を選ぶ
def l003():
    d = json.loads((ANS / "A01-PROG-003/experiment/structures.json").read_text(encoding="utf-8"))

    # 1. ハッシュ表とぶつかり（figlib）
    f = Fig(980, 380, "ハッシュ表：キーから場所を計算する。ぶつかったら、となりを順にのぞく")
    f.text(240, 70, "よいハッシュ：ばらける", size=13, weight="bold", color=C.TEAL)
    f.text(730, 70, "悪いハッシュ：同じ場所に集まる", size=13, weight="bold", color=C.CORAL)
    for side, x0, color, fill, filled in ((0, 60, C.TEAL, C.TEAL_L, [1, 4, 6, 9]), (1, 550, C.CORAL, C.CORAL_L, [3, 4, 5, 6, 7, 8])):
        for i in range(12):
            f.box(x0 + i * 30, 170, 30, 40, "", fill=fill if i in filled else C.WHITE, stroke=color, size=10)
        f.text(x0 + 180, 235, "場所（スロット）", size=10, color=C.GRAY_D)
    for j, (k, slot) in enumerate((("M00001", 1), ("M00002", 6), ("M00003", 9), ("M00004", 4))):
        x = 50 + j * 95
        f.box(x, 95, 80, 30, k, fill=C.WHITE, stroke=C.GRAY_D, size=10, mono=True)
        f.arrow(x + 40, 125, 60 + slot * 30 + 15, 170, color=C.TEAL)
    for j, k in enumerate(("M00012", "M00021", "M00030", "M00102")):
        x = 545 + j * 95
        f.box(x, 95, 80, 30, k, fill=C.WHITE, stroke=C.GRAY_D, size=10, mono=True)
        f.arrow(x + 40, 125, 550 + 3 * 30 + 15, 170, color=C.CORAL)
    f.text(730, 262, "どれも文字の番号の合計が同じ → 同じ場所", size=11, color=C.CORAL)
    f.text(730, 282, "→ 空くまで、となりを1つずつのぞく", size=11, color=C.CORAL)
    lk = d["lookup"]
    f.note(60, 305, 860, 55, f"実験（会員5万人）：よいハッシュは平均 {lk['hash']['probes_avg']} か所のぞいて見つかる。"
                              f"文字を足すだけのハッシュは、値が {lk['bad_hash_distinct']} 種類しかなく、"
                              f"平均 {lk['bad_hash']['probes_avg']:,.0f} か所。作るのに {lk['bad_hash']['build_s']:.0f} 秒", size=11)
    f.save(OUT / "ds-hash.svg", "よいハッシュではキーがばらばらの場所に入り、悪いハッシュでは同じ場所に集まって、となりを順にのぞくことになる様子を比べた図")

    # 2. ヒープと木（figlib）
    f = Fig(980, 400, "ヒープは「いちばん小さいもの」がすぐ取れる。木は「範囲」で探せる")
    f.text(230, 70, "ヒープ（配列で持つ）", size=13, weight="bold")
    pos = {0: (230, 110), 1: (150, 175), 2: (310, 175), 3: (110, 240), 4: (190, 240), 5: (270, 240)}
    vals = [3, 8, 5, 12, 9, 7]
    for i, (x, y) in pos.items():
        if i:
            px, py = pos[(i - 1) // 2]
            f.line(px, py + 15, x, y - 15, color=C.GRAY_D)
    for i, (x, y) in pos.items():
        f.box(x - 22, y - 15, 44, 30, str(vals[i]), fill=C.TEAL_L if i == 0 else C.WHITE, stroke=C.TEAL, size=12)
    for i, v in enumerate(vals):
        f.box(70 + i * 50, 290, 50, 30, str(v), fill=C.TEAL_L if i == 0 else C.WHITE, stroke=C.TEAL, size=12)
        f.text(95 + i * 50, 338, str(i), size=10, color=C.GRAY_D)
    f.text(220, 362, "親 ≦ 子（k の子は 2k+1 と 2k+2）", size=11, color=C.TEAL)
    tr = d["tree"]
    f.text(700, 70, "二分探索木：並んだ順に入れると", size=13, weight="bold")
    for i in range(5):
        f.box(500 + i * 38, 100 + i * 42, 34, 28, str(i + 1), fill=C.CORAL_L, stroke=C.CORAL, size=11)
        if i:
            f.line(500 + (i - 1) * 38 + 30, 100 + (i - 1) * 42 + 28, 500 + i * 38 + 6, 100 + i * 42, color=C.CORAL)
    f.text(600, 330, f"1本の列になる（3000個で深さ {tr['sorted']['plain_height']}）", size=11, color=C.CORAL)
    tpos = {0: (840, 110), 1: (780, 175), 2: (900, 175), 3: (750, 240), 4: (810, 240), 5: (870, 240), 6: (930, 240)}
    tv = [4, 2, 6, 1, 3, 5, 7]
    for i, (x, y) in tpos.items():
        if i:
            px, py = tpos[(i - 1) // 2]
            f.line(px, py + 14, x, y - 14, color=C.GRAY_D)
    for i, (x, y) in tpos.items():
        f.box(x - 17, y - 14, 34, 28, str(tv[i]), fill=C.TEAL_L, stroke=C.TEAL, size=11)
    f.text(840, 290, "トリープ：乱数の優先度で回転", size=11, color=C.TEAL)
    f.text(840, 310, f"→ 並んだ順でも深さ {tr['sorted']['treap_height']}", size=11, color=C.TEAL)
    f.save(OUT / "ds-heap-tree.svg", "ヒープを配列で持つ様子と、二分探索木を並んだ順で作ると1本の列になり、トリープなら低い木になる様子を並べた図")

    # 3. ぶつかると2乗で遅くなる（matplotlib）
    plt = mpl_setup()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2))
    co = d["dict_collide_s"]
    ns = [int(n) for n in co]
    a1.plot(ns, [co[str(n)] for n in ns], "o-", color=C.CORAL)
    for n in ns:
        a1.annotate(f"{co[str(n)]:.3f}秒", (n, co[str(n)]), textcoords="offset points", xytext=(-10, 8), fontsize=8.5)
    a1.set_xticks(ns)
    a1.set_xlabel("入れた数")
    a1.set_ylabel("秒")
    a1.set_ylim(0, 1.05)
    a1.set_title("Python の dict でも、ハッシュが全部同じだと\n数が2倍で時間が4倍", loc="left", fontsize=10)
    tk = d["topk_s"]
    parts = [("sorted して先頭10件", tk["sorted"]), ("heapq.nlargest(10)", tk["nlargest"]),
             ("自作の top_k（Python）", tk["top_k"]), ("list.pop(0) を10万回", d["pop0_s"]),
             ("deque.popleft() を10万回", d["popleft_s"])]
    a2.barh(range(5), [p[1] for p in parts], color=[C.GRAY, C.TEAL, C.MUSTARD, C.CORAL, C.TEAL])
    for i, (_, v) in enumerate(parts):
        a2.text(v + 0.01, i, f"{v:.3f}秒", va="center", fontsize=8.5)
    a2.set_yticks(range(5), [p[0] for p in parts], fontsize=9)
    a2.invert_yaxis()
    a2.set_xlim(0, 0.8)
    a2.set_title("100万個から上位10件／先頭から取り出す", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "ds-results.svg")



# ---------------------------------------------------------------- 004 アルゴリズムと計算量
def l004():
    d = json.loads((ANS / "A01-PROG-004/experiment/algo.json").read_text(encoding="utf-8"))

    # 1. クイックソートの分け方（figlib）
    f = Fig(980, 400, "クイックソート：ピボットで分ける。分け方が偏ると、段の数が n になる")
    f.text(240, 70, "ばらばらの入力：半分くらいに分かれる", size=12, weight="bold", color=C.TEAL)
    rows = [[(0, 8)], [(0, 4), (4, 8)], [(0, 2), (2, 4), (4, 6), (6, 8)]]
    for depth, row in enumerate(rows):
        for a, b in row:
            f.box(60 + a * 45, 100 + depth * 60, (b - a) * 45 - 6, 36, "", fill=C.TEAL_L, stroke=C.TEAL)
    f.text(240, 300, "段の数は約 log₂ n、1段で約 n 回比べる", size=11, color=C.TEAL)
    f.text(240, 322, "→ 全部で約 n log n", size=11, color=C.TEAL)
    f.text(730, 70, "並んだ入力で、先頭をピボットにすると", size=12, weight="bold", color=C.CORAL)
    for depth in range(5):
        w = (8 - depth) * 45
        f.box(550 + depth * 45, 100 + depth * 40, w - 6, 30, "", fill=C.CORAL_L, stroke=C.CORAL)
        f.box(550 + depth * 45, 100 + depth * 40, 39, 30, "p", fill=C.CORAL, stroke=C.CORAL, size=11)
    f.text(730, 320, "1つずつしか減らない：段の数が n", size=11, color=C.CORAL)
    f.text(730, 342, "→ 比べる回数は n(n−1)/2、再帰の深さも n", size=11, color=C.CORAL)
    nv = d["naive_first_pivot"]
    f.note(60, 352, 420, 34, f"先頭ピボット・並んだ4000個：{nv['sorted'][2]:,} 回（ばらばらなら {nv['random'][2]:,} 回）", size=10)
    f.save(OUT / "algo-quick.svg", "ばらばらの入力なら半分ずつ分かれてlog n段で終わり、並んだ入力で先頭をピボットにすると、1つずつしか減らずn段かかる様子を比べた図")

    # 2. 比べた回数（matplotlib）
    plt = mpl_setup()
    ns = [1000, 2000, 4000, 8000, 16000]
    cm = d["comparisons"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.3), sharey=True)
    for ax, kind, title in zip(axes, ("random", "sorted", "few"), ("ばらばら", "並んでいる", "10種類の値だけ")):
        for name, color, ls in (("quicksort", C.TEAL, "-"), ("heapsort", C.MUSTARD, "-"), ("mergesort", C.GRAY_D, "--"), ("sorted", C.CORAL, "-")):
            ax.plot(ns, cm[f"{name}/{kind}"], ls, marker="o", ms=3.5, color=color, label=name)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("n")
        ax.set_xticks([4000, 8000, 16000])
    axes[0].set_ylabel("比べた回数")
    axes[0].legend(fontsize=8, frameon=False)
    fig.suptitle("比べた回数：自作の3つと sorted（Timsort）。sorted は並んだ入力で n−1 回", fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    mpl_save(fig, OUT / "algo-compare.svg")

    # 3. 時間とメモリ（matplotlib）
    tm, mem = d["time_200k"], d["mem_200k_mib"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3), gridspec_kw={"width_ratios": [1.5, 1]})
    names = ["quicksort", "heapsort", "mergesort", "sorted"]
    vals = [tm[f"{n}/random"] for n in names]
    a1.barh(range(4), vals, color=[C.TEAL, C.MUSTARD, C.GRAY, C.CORAL])
    for i, v in enumerate(vals):
        a1.text(v + 0.004, i, f"{v:.3f}秒", va="center", fontsize=8.5)
    a1.set_yticks(range(4), names, fontsize=9)
    a1.invert_yaxis()
    a1.set_xlim(0, 0.32)
    a1.set_title("ばらばらの整数20万個：時間", loc="left", fontsize=10)
    mv = [mem[n] for n in names]
    a2.barh(range(4), mv, color=[C.TEAL, C.MUSTARD, C.GRAY, C.CORAL])
    for i, v in enumerate(mv):
        a2.text(v + 0.05, i, f"{v:.2f} MiB", va="center", fontsize=8.5)
    a2.set_yticks(range(4), names, fontsize=9)
    a2.invert_yaxis()
    a2.set_xlim(0, 4.2)
    a2.set_title("余分に使ったメモリ（peak）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "algo-cost.svg")



# ---------------------------------------------------------------- 005 型を使いこなす
def l005():
    d = json.loads((ANS / "A01-PROG-005/experiment/types.json").read_text(encoding="utf-8"))

    # 1. Any の境目（figlib）
    f = Fig(980, 380, "型のない関数は Any を返す。Any にふれたところから、mypy は何も言わなくなる")
    f.box(60, 90, 240, 70, "find_member(mid)", fill=C.WHITE, stroke=C.GRAY_D, size=13, mono=True, sub="型なし → 返す値は Any")
    f.box(60, 220, 240, 70, "m[\"rank\"]", fill=C.WHITE, stroke=C.GRAY_D, size=13, mono=True, sub="Any なので、何をしても通る")
    f.arrow(180, 160, 180, 220, color=C.GRAY_D)
    f.text(180, 320, "None かもしれないのに、エラー 0 件", size=11, color=C.CORAL)
    f.box(540, 90, 380, 70, "find_member(mid: str) -> Member | None", fill=C.TEAL_L, stroke=C.TEAL, size=12, mono=True, sub="型を付けた")
    f.box(540, 220, 380, 70, "m[\"rank\"]", fill=C.CORAL_L, stroke=C.CORAL, size=13, mono=True, sub="Member | None は添字で取れない")
    f.arrow(730, 160, 730, 220, color=C.TEAL)
    s2 = d["steps"]["step2（型だけ付けた）"]["default"]
    f.text(730, 320, f"型だけ付けると、ふつうの設定で {len(s2)} 件見つかる（中身は同じ）", size=11, color=C.TEAL)
    f.arrow(330, 190, 510, 190, label="型を付ける", label_size=11, color=C.TEAL)
    f.save(OUT / "types-any.svg", "型のない関数はAnyを返すので、Noneかもしれない値を使ってもエラーが出ない。型を付けると、同じコードでエラーが見つかる様子を比べた図")

    # 2. Protocol（figlib）
    f = Fig(980, 400, "Protocol：継承していなくても、形（メソッドとその型）が合えば渡せる")
    f.box(370, 70, 240, 60, "Notifier（Protocol）", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="send(to: str, body: str) -> bool")
    f.box(60, 210, 240, 60, "EmailNotifier", fill=C.TEAL_L, stroke=C.TEAL, size=13, sub="send(to: str, body: str) -> bool")
    f.box(370, 210, 240, 60, "BadNotifier", fill=C.CORAL_L, stroke=C.CORAL, size=13, sub="send(to: int) -> bool")
    f.box(680, 210, 240, 60, "LineNotifier", fill=C.CORAL_L, stroke=C.CORAL, size=13, sub="send(to)（型なし・引数が足りない）")
    f.arrow(180, 210, 430, 130, color=C.TEAL, label="mypy：OK", label_size=10)
    f.arrow(490, 210, 490, 130, color=C.CORAL, dash="5,4", label="mypy：エラー", label_size=10)
    f.arrow(800, 210, 560, 130, color=C.CORAL, dash="5,4")
    rt = d["runtime"]
    f.note(60, 300, 860, 80, "runtime_checkable の isinstance は、メソッドの名前があるかしか見ない。\n"
                              f"LineNotifier も isinstance は {rt['isinstance_line_is_notifier']}。呼ぶと TypeError（引数が足りない）。\n"
                              "引数や戻り値の型を確かめるのは、mypy の仕事", size=11)
    f.save(OUT / "types-protocol.svg", "Notifierの形に合うEmailNotifierはmypyで通り、引数の型が違うBadNotifierと引数が足りないLineNotifierはエラーになる様子を表した図")

    # 3. 見つかったエラーの数（matplotlib）
    plt = mpl_setup()
    steps = list(d["steps"])
    modes = [("default", "ふつう", C.GRAY), ("untyped_defs", "型のない関数も中を見る", C.MUSTARD), ("strict", "strict", C.TEAL)]
    fig, ax = plt.subplots(figsize=(9.5, 3.4))
    import numpy as np
    x = np.arange(len(steps))
    for i, (k, label, color) in enumerate(modes):
        vals = [len(d["steps"][s][k]) for s in steps]
        ax.bar(x + (i - 1) * 0.26, vals, 0.26, color=color, label=label)
        for xi, v in zip(x, vals):
            ax.text(xi + (i - 1) * 0.26, v + 0.15, str(v), ha="center", fontsize=8.5)
    ax.set_xticks(x, ["型なし", "find_member だけ", "型を全部付けた（中身は同じ）"], fontsize=9)
    ax.set_ylabel("mypy のエラー")
    ax.set_ylim(0, 9.5)
    ax.legend(fontsize=8.5, frameon=False, loc="upper left")
    ax.set_title("同じ shop のコードに型を足していくと、隠れていたまちがいが見えてくる（型なしの strict は「型がない」という指摘）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "types-steps.svg")



# ---------------------------------------------------------------- 006 小さな言語を作る
def l006():
    d = json.loads((ANS / "A01-PROG-006/experiment/dsl.json").read_text(encoding="utf-8"))

    # 1. 文字 → 字句 → 木 → 値（figlib）
    f = Fig(980, 440, "ルールの文字を、字句に分け、木にして、たどって値を出す")
    f.box(40, 70, 900, 40, 'items >= 5 and rank == "gold"', fill=C.WHITE, stroke=C.GRAY_D, size=14, mono=True)
    f.text(20, 95, "①", size=13, weight="bold")
    toks = [("NAME", "items"), ("OP", ">="), ("NUMBER", "5"), ("KW", "and"), ("NAME", "rank"), ("OP", "=="), ("STRING", '"gold"')]
    x = 40
    for kind, v in toks:
        w = 118
        f.box(x, 140, w, 44, v, fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12, mono=True, sub=kind)
        x += w + 11
    f.text(20, 167, "②", size=13, weight="bold")
    f.text(960, 167, "字句", size=11, color=C.GRAY_D, anchor="end")
    nodes = {"and": (490, 225), ">=": (330, 290), "==": (650, 290), "items": (250, 355), "5": (410, 355), "rank": (570, 355), '"gold"': (730, 355)}
    for a, b in (("and", ">="), ("and", "=="), (">=", "items"), (">=", "5"), ("==", "rank"), ("==", '"gold"')):
        f.line(nodes[a][0], nodes[a][1] + 16, nodes[b][0], nodes[b][1] - 16, color=C.GRAY_D)
    for k, (cx, cy) in nodes.items():
        f.box(cx - 45, cy - 16, 90, 32, k, fill=C.TEAL_L, stroke=C.TEAL, size=12, mono=True)
    f.text(20, 290, "③", size=13, weight="bold")
    f.text(960, 290, "構文の木", size=11, color=C.GRAY_D, anchor="end")
    f.text(490, 410, "④ 下から計算：items=6 なら True、rank=\"gold\" なら True → and で True", size=12, color=C.TEAL)
    f.save(OUT / "dsl-pipeline.svg", "ルールの文字を字句に分け、強さの順に構文の木にして、下から計算して値を出す流れを表した図")

    # 2. eval と自作の言語で、届く範囲（figlib）
    f = Fig(980, 400, "eval は Python の全部に届く。自作の言語は、決めた名前と関数にしか届かない")
    f.rect(40, 70, 440, 300, fill=C.CORAL_L, stroke=C.CORAL, rx=12)
    f.text(260, 100, "eval（__builtins__ を空にしても）", size=13, weight="bold", color=C.CORAL)
    f.box(170, 130, 180, 40, "店長のルール", fill=C.WHITE, stroke=C.CORAL, size=12)
    ya = d["yamada_attacks"]
    for i, (label, txt) in enumerate((("().__class__ … __subclasses__()", "os の listdir に届いた"),
                                      ("9 ** 9 ** 9", ya["big_power"]["out"]),
                                      ("[0] * 10 ** 10", "メモリが足りず止められた"))):
        f.text(70, 205 + i * 50, label, size=11, anchor="start", weight="bold")
        f.text(90, 225 + i * 50, "→ " + txt, size=11, anchor="start", color=C.CORAL)
    f.rect(520, 70, 420, 300, fill=C.TEAL_L, stroke=C.TEAL, rx=12)
    f.text(730, 100, "自作の言語", size=13, weight="bold", color=C.TEAL)
    f.box(640, 130, 180, 40, "店長のルール", fill=C.WHITE, stroke=C.TEAL, size=12)
    f.text(560, 205, "使える名前：total items rank hour weekday rain", size=11, anchor="start")
    f.text(560, 230, "使える関数：min max floor", size=11, anchor="start")
    f.text(560, 255, "使える記号：+ − * / 比べる記号 and or not", size=11, anchor="start")
    f.text(560, 290, ". や ** は字句の段階で止まる", size=11, anchor="start", color=C.TEAL)
    f.text(560, 315, "深すぎる式・計算の多すぎる式も止める", size=11, anchor="start", color=C.TEAL)
    f.save(OUT / "dsl-reach.svg", "evalでは店長のルールからosの関数に届き、大きな計算やメモリで止まることもある。自作の言語では、決めた名前と関数と記号しか使えない様子を比べた図")

    # 3. 速さ（matplotlib）
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(9.5, 2.6))
    vals = [("eval（毎回、文字から）", d["eval_s"], C.CORAL), ("自作の言語（1回だけ構文解析）", d["mine_s"], C.TEAL),
            ("eval（compile してから）", d["eval_compiled_s"], C.GRAY)]
    ax.barh(range(3), [v[1] for v in vals], color=[v[2] for v in vals])
    for i, v in enumerate(vals):
        ax.text(v[1] + 0.004, i, f"{v[1]:.3f}秒", va="center", fontsize=9)
    ax.set_yticks(range(3), [v[0] for v in vals], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.32)
    ax.set_title(f"注文 {d['orders']:,} 件にルールを当てた時間（構文解析は1回 {d['parse_ms']} ミリ秒）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "dsl-speed.svg")



# ---------------------------------------------------------------- 007 テストの戦略
def l007():
    d = json.loads((ANS / "A01-PROG-007/experiment/testing.json").read_text(encoding="utf-8"))

    # 1. テストの代役（figlib）
    f = Fig(980, 380, "テストの代役：本物に近いほど見つかるまちがいが多く、遠いほど速くて手軽")
    cols = [("本物", "SQLite のファイル\nや本番のDB", C.TEAL, C.TEAL_L), ("フェイク", "メモリの SQLite\n記録するだけの通知", C.TEAL, C.TEAL_L),
            ("autospec のモック", "本物と同じ名前と\n引数しか受けない", C.MUSTARD, C.MUSTARD_L), ("MagicMock", "どんな名前・引数\nでも受け付ける", C.CORAL, C.CORAL_L)]
    for i, (name, sub, st, fill) in enumerate(cols):
        x = 40 + i * 235
        f.box(x, 80, 210, 90, name, fill=fill, stroke=st, size=14)
        f.text(x + 105, 145, sub.split("\n")[0], size=10.5, color=C.GRAY_D)
        f.text(x + 105, 160, sub.split("\n")[1], size=10.5, color=C.GRAY_D)
    f.arrow(60, 200, 920, 200, color=C.GRAY_D)
    f.text(60, 222, "本物に近い（SQL のまちがい・型のまちがいも見つかる）", size=11, anchor="start", color=C.TEAL)
    f.text(920, 222, "速い・準備が軽い", size=11, anchor="end", color=C.CORAL)
    f.note(40, 250, 900, 100, "MagicMock は、何を呼んでも新しい MagicMock を返す。\n"
                              "本物にないメソッド・引数の数のまちがい・名前の書きまちがいでも、テストは通ってしまう。\n"
                              "autospec（create_autospec）なら、本物と同じ名前と引数でないとエラーになる", size=11.5)
    f.save(OUT / "test-doubles.svg", "本物・フェイク・autospecのモック・MagicMockを並べ、本物に近いほどまちがいが見つかり、遠いほど速い様子を表した図")

    # 2. プロパティベーステストの縮小（figlib）
    path = [(1060, 2094, 3980), (0, 2094, 3980), (0, 1047, 3980), (0, 262, 3980), (0, 101, 3980), (0, 100, 3980),
            (0, 100, 995), (0, 100, 125), (0, 100, 101), (0, 100, 100)]
    f = Fig(980, 420, "プロパティベーステスト：たくさん作ってためし、崩れたら小さくしていく")
    f.box(40, 70, 260, 60, "性質", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="使ったあとの残高は 0 以上")
    f.box(360, 70, 260, 60, "でたらめに作る", fill=C.WHITE, stroke=C.GRAY_D, size=13, sub="残高・使う・支払い")
    f.box(680, 70, 260, 60, "崩れた！", fill=C.CORAL_L, stroke=C.CORAL, size=13, sub="2回目で見つかった")
    f.arrow(300, 100, 360, 100)
    f.arrow(620, 100, 680, 100)
    f.text(490, 170, "1つずつ小さくして、まだ崩れるなら採用する（17回）", size=12, color=C.TEAL)
    for i, (b, u, t) in enumerate(path):
        x = 40 + (i % 5) * 186
        y = 200 + (i // 5) * 80
        last = i == len(path) - 1
        f.box(x, y, 170, 44, f"redeem({b}, {u}, {t})", fill=C.TEAL_L if last else C.WHITE, stroke=C.TEAL if last else C.GRAY_D,
              size=11, mono=True)
        if i % 5 != 4 and not last:
            f.arrow(x + 170, y + 22, x + 186, y + 22, color=C.GRAY_D)
    f.text(490, 378, "いちばん小さい例：残高0で100ポイント使える → 残高が −100", size=12, color=C.CORAL, weight="bold")
    f.save(OUT / "test-shrink.svg", "でたらめに作った入力で性質が崩れたあと、値を1つずつ小さくして、残高0・使う100・支払い100という小さな例までたどり着く様子を表した図")

    # 3. カバレッジとミューテーション（matplotlib）
    plt = mpl_setup()
    cov = d["coverage_yamada"]
    mu = d["mutation_yamada_original"]
    fig, ax = plt.subplots(figsize=(9.5, 2.6))
    vals = [("行のカバレッジ", cov["hit"] / cov["executable"], f"{cov['hit']}/{cov['executable']} 行"),
            ("ミューテーションスコア", mu["score"], f"{mu['killed']}/{mu['total']} 個を倒した")]
    ax.barh(range(2), [v[1] * 100 for v in vals], color=[C.GRAY, C.CORAL])
    for i, v in enumerate(vals):
        ax.text(v[1] * 100 + 1, i, f"{v[1]:.0%}（{v[2]}）", va="center", fontsize=9)
    ax.set_yticks(range(2), [v[0] for v in vals], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 135)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_title("山田さんのテスト（9個、全部通る）：全部の行を通っても、変えたコードの3分の1を見逃す", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "test-scores.svg")



# ---------------------------------------------------------------- 008 設計の原則と層
def _edge(f, a, b, color=C.INK, dash=None):
    """箱 a=(x,y,w,h) の縁から、箱 b の縁へ矢印を引く。"""
    ax, ay = a[0] + a[2] / 2, a[1] + a[3] / 2
    bx, by = b[0] + b[2] / 2, b[1] + b[3] / 2

    def clip(cx, cy, w, h, dx, dy):
        tx = (w / 2) / abs(dx) if dx else 1e9
        ty = (h / 2) / abs(dy) if dy else 1e9
        t = min(tx, ty)
        return cx + dx * t, cy + dy * t

    x1, y1 = clip(ax, ay, a[2], a[3], bx - ax, by - ay)
    x2, y2 = clip(bx, by, b[2], b[3], ax - bx, ay - by)
    f.arrow(x1, y1, x2, y2, color=color, dash=dash)


def l008():
    d = json.loads((ANS / "A01-PROG-008/experiment/design.json").read_text(encoding="utf-8"))

    # 1. 依存のグラフ（figlib）
    f = Fig(980, 480, "import の向き：絡み合った版と、作り直した版")
    f.text(250, 62, "絡み合った版（tangled）", size=14, weight="bold", color=C.CORAL)
    f.text(735, 62, "作り直した版（cafe）", size=14, weight="bold", color=C.TEAL)
    T = {"web": (190, 85, 120, 40), "pricing": (30, 200, 120, 40), "models": (350, 200, 120, 40),
         "db": (190, 320, 120, 40), "mail": (350, 400, 120, 40)}
    cyc = {("db", "models"), ("models", "pricing"), ("pricing", "db")}
    for k, b in T.items():
        inc = k in {"db", "models", "pricing"}
        f.box(*b, k, fill=C.CORAL_L if inc else C.WHITE, stroke=C.CORAL if inc else C.GRAY_D, size=13, mono=True)
    for a, b in [("web", "pricing"), ("web", "models"), ("web", "db"), ("web", "mail"), ("mail", "db"), ("db", "models"),
                 ("models", "pricing"), ("pricing", "db")]:
        _edge(f, T[a], T[b], color=C.CORAL if (a, b) in cyc else C.GRAY_D)
    f.text(30, 410, "db → models → pricing → db の循環", size=11, anchor="start", color=C.CORAL)
    f.text(30, 427, "（どれを変えても3つとも影響を受ける）", size=11, anchor="start", color=C.CORAL)
    f.line(490, 70, 490, 450, color=C.GRAY, dash="4 4")
    K = {"main": (675, 85, 120, 40), "adapters": (530, 190, 120, 40), "service": (820, 190, 120, 40),
         "ports": (820, 295, 120, 40), "domain": (675, 395, 120, 40)}
    for k, b in K.items():
        core = k == "domain"
        f.box(*b, k, fill=C.TEAL_L if core else C.WHITE, stroke=C.TEAL if core else C.GRAY_D, size=13, mono=True)
    for a, b in [("main", "adapters"), ("main", "service"), ("adapters", "domain"), ("service", "ports"),
                 ("service", "domain"), ("ports", "domain")]:
        _edge(f, K[a], K[b], color=C.TEAL)
    f.text(735, 457, "矢印はすべて下向き（循環なし）", size=11, color=C.TEAL)
    f.save(OUT / "design-graph.svg", "絡み合った版ではdb・models・pricingが輪になってお互いをimportし、作り直した版ではmainから決まりの部品まで矢印がすべて一方向に並ぶ様子を比べた図")

    # 2. 依存の向きを逆にする（figlib）
    f = Fig(980, 420, "依存を内側へ：決まり（domain）は外のものを知らない")
    cx, cy = 230, 235
    for (w, h, label, fill, st) in [(400, 300, "adapters・main（本物の部品と組み立て）", C.CORAL_L, C.CORAL),
                                     (300, 210, "service（手順）", C.MUSTARD_L, C.MUSTARD),
                                     (200, 130, "ports（口）", C.WHITE, C.TEAL),
                                     (110, 56, "", C.TEAL_L, C.TEAL)]:
        f.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, stroke=st, rx=14)
        if label:
            f.text(cx, cy - h / 2 + 20, label, size=12, color=C.INK)
    f.text(cx, cy + 5, "domain", size=14, weight="bold", mono=True)
    for x1, y1, x2, y2 in [(40, 235, 115, 235), (420, 235, 345, 235)]:
        f.arrow(x1, y1, x2, y2, color=C.INK)
    f.text(cx, 405, "矢印（import）は外から内へだけ", size=12, color=C.TEAL)
    f.text(720, 70, "前：手順が本物を直接使う", size=13, weight="bold", color=C.CORAL)
    f.box(520, 90, 170, 44, "pricing.calc", fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True)
    for i, t in enumerate(["db（sqlite3）", "datetime.now()", "mail（ファイル）"]):
        f.box(760, 82 + i * 30, 170, 26, t, fill=C.CORAL_L, stroke=C.CORAL, size=11, mono=True)
        f.arrow(690, 112, 760, 95 + i * 30, color=C.CORAL)
    f.text(720, 210, "後：手順は口だけを知り、本物は口に合わせる", size=13, weight="bold", color=C.TEAL)
    f.box(520, 240, 170, 44, "OrderService", fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True)
    f.box(760, 240, 170, 44, "Store（口）", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.arrow(690, 262, 760, 262, color=C.TEAL, label="使う", label_size=10)
    f.box(640, 330, 140, 36, "SqliteStore", fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True)
    f.box(800, 330, 140, 36, "テスト用の Store", fill=C.WHITE, stroke=C.GRAY_D, size=11)
    f.arrow(710, 330, 820, 284, color=C.TEAL, dash="5 4")
    f.arrow(870, 330, 860, 284, color=C.TEAL, dash="5 4")
    f.text(730, 392, "点線：口に合わせて作る（差しかえられる）", size=11, color=C.GRAY_D)
    f.save(OUT / "design-inward.svg", "決まりを中心に、口・手順・本物の部品を外側に重ね、importが外から内へだけ向く様子と、手順が本物を直接使う形から口を通して使う形への変化を表した図")

    # 3. 数字（matplotlib）
    plt = mpl_setup()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.0), gridspec_kw={"width_ratios": [1, 1.2]})
    vals = [("tangled.db", d["tangled"]["impact"]["tangled.db"], C.CORAL),
            ("cafe.adapters", d["cafe"]["impact"]["cafe.adapters"], C.TEAL)]
    a1.barh(range(2), [v[1] for v in vals], color=[v[2] for v in vals])
    for i, v in enumerate(vals):
        a1.text(v[1] + 0.08, i, f"{v[1]} / 4", va="center", fontsize=9)
    a1.set_yticks(range(2), [v[0] for v in vals], fontsize=9)
    a1.invert_yaxis()
    a1.set_xlim(0, 5)
    a1.set_title("データベースの部品を変えると、\n影響を受けうるほかの部品の数", loc="left", fontsize=9.5)
    t = d["per_test_us"]
    vals = [("tangled（ファイルのDB・差しかえ）", t["tangled"], C.CORAL), ("cafe 手順（メモリのDB）", t["cafe_service_memory_db"], C.MUSTARD),
            ("cafe 決まりだけ", t["cafe_domain"], C.TEAL)]
    a2.barh(range(3), [v[1] for v in vals], color=[v[2] for v in vals])
    a2.set_xscale("log")
    for i, v in enumerate(vals):
        a2.text(v[1] * 1.15, i, f"{v[1]:,} µs", va="center", fontsize=9)
    a2.set_yticks(range(3), [v[0] for v in vals], fontsize=9)
    a2.invert_yaxis()
    a2.set_xlim(0.1, 30000)
    a2.set_title("LUNCH100 を確かめるテスト1つにかかる時間（対数）", loc="left", fontsize=9.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "design-numbers.svg")



# ---------------------------------------------------------------- 009 配布できるパッケージ
def l009():
    d = json.loads((ANS / "A01-PROG-009/experiment/package.json").read_text(encoding="utf-8"))

    # 1. wheel ができて入るまで（figlib）
    f = Fig(980, 430, "pip install . のあいだに起きていること")
    f.rect(20, 80, 180, 120, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(110, 108, "pyproject.toml", size=13, mono=True, weight="bold")
    for i, t in enumerate(["build-backend", "[project] 名前・版", "[project.scripts]"]):
        f.text(110, 140 + i * 18, t, size=10.5, color=C.GRAY_D)
    f.box(290, 100, 150, 80, "minibuild", fill=C.WHITE, stroke=C.GRAY_D, size=13, mono=True, sub="build_wheel()")
    f.arrow(200, 140, 290, 140)
    f.text(245, 128, "pip が呼ぶ", size=10, color=C.GRAY_D)
    f.rect(490, 70, 240, 300, fill=C.TEAL_L, stroke=C.TEAL, rx=12)
    f.text(610, 92, "uitho_points-2.1.0-py3-none-any.whl", size=10.5, mono=True)
    f.text(610, 110, "（中身は zip）", size=10, color=C.GRAY_D)
    rows = [("uitho_points/", "パッケージの .py", C.WHITE), ("dist-info/METADATA", "名前・版・要る Python・依存", C.WHITE),
            ("dist-info/WHEEL", "形式の版・タグ", C.WHITE), ("dist-info/entry_points.txt", "コマンドの名前 → 関数", C.WHITE),
            ("dist-info/RECORD", "ファイルごとの sha256 と大きさ", C.WHITE)]
    for i, (a, b, fill) in enumerate(rows):
        f.box(505, 125 + i * 48, 210, 40, a, fill=fill, stroke=C.TEAL, size=10.5, mono=True, sub=b)
    f.arrow(440, 140, 490, 140)
    f.box(790, 110, 160, 60, "site-packages", fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True, sub="import できる")
    f.box(790, 210, 160, 60, "bin/uitho-points", fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True, sub="コマンドができる")
    f.box(790, 310, 160, 60, "importlib.metadata", fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True, sub="版を読める")
    for y in (140, 240, 340):
        f.arrow(730, 220, 790, y, color=C.TEAL)
    f.text(250, 300, "build-system の requires が空なので、", size=11, anchor="start", color=C.GRAY_D)
    f.text(250, 318, "インターネットなし（--no-index）で入った", size=11, anchor="start", color=C.GRAY_D)
    f.text(610, 400, "同じ中身なら同じ wheel（2回作って sha256 が一致）", size=11, color=C.TEAL)
    f.save(OUT / "pkg-wheel.svg", "組み立て係がpyproject.tomlからwheelを作り、pipがwheelの中身からimportできる場所・コマンド・版の情報を作る流れを表した図")

    # 2. 条件を数直線に（matplotlib）
    plt = mpl_setup()
    vs = ["1.9", "2.0rc1", "2.0", "2.1", "2.2", "2.2.post1", "2.9", "3.0rc1", "3.0", "3.1"]
    specs = [">=2.0,<3", "~=2.2", "==2.*", "<2.0"]
    import sys as _s
    _s.path.insert(0, str(ANS / "A01-PROG-009"))
    import verspec
    fig, ax = plt.subplots(figsize=(10, 2.9))
    for i, sp in enumerate(specs):
        S = verspec.Spec(sp)
        for j, v in enumerate(vs):
            ok = S.contains(v)
            ax.scatter(j, i, s=150, color=C.TEAL if ok else C.WHITE, edgecolors=C.TEAL if ok else C.GRAY, linewidths=1.4,
                       zorder=3)
    ax.set_xticks(range(len(vs)), vs, fontsize=9)
    ax.set_yticks(range(len(specs)), specs, fontsize=9.5)
    for t in ax.get_yticklabels():
        t.set_fontfamily("monospace")
    ax.invert_yaxis()
    ax.set_xlim(-0.6, len(vs) - 0.4)
    ax.grid(axis="y", alpha=0.3)
    ax.set_title("条件が含むバージョン（塗った丸）：pre-release（rc）は、求めないかぎり含まない", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "pkg-spec.svg")

    # 3. 解決のやり直し（figlib）
    f = Fig(980, 400, "依存の解決：新しい版から試し、ぶつかったら戻って次を試す（レジの例）")
    f.box(390, 70, 200, 44, "レジ：uitho-coupon<2・uitho-receipt", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=11)
    f.box(390, 150, 200, 44, "uitho-coupon 1.4.1", fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True, sub="points ~=1.9 を求める")
    f.arrow(490, 114, 490, 150)
    f.box(160, 240, 250, 56, "uitho-receipt 1.0.0", fill=C.CORAL_L, stroke=C.CORAL, size=12, mono=True,
          sub="points >=2.0 を求める → ~=1.9 とぶつかる")
    f.box(570, 240, 250, 56, "uitho-receipt 0.9.0", fill=C.TEAL_L, stroke=C.TEAL, size=12, mono=True, sub="money <1.2 を求める")
    f.arrow(450, 194, 300, 240, color=C.CORAL, label="① 新しい版", label_size=10)
    f.arrow(530, 194, 690, 240, color=C.TEAL, label="② 戻って次", label_size=10)
    f.text(285, 320, "✗ 合う uitho-points がない", size=12, color=C.CORAL)
    f.box(570, 320, 250, 44, "points 1.9.2・money 1.0.0", fill=C.TEAL_L, stroke=C.TEAL, size=12, mono=True)
    f.arrow(695, 296, 695, 320, color=C.TEAL)
    f.text(870, 345, "✓ 決まり", size=12, color=C.TEAL, anchor="start")
    f.text(490, 390, "黙って古い uitho-receipt（0.9.0）になることに注意", size=11, color=C.GRAY_D)
    f.save(OUT / "pkg-resolve.svg", "レジの依存を解くとき、新しいuitho-receipt 1.0.0はuitho-pointsの条件とぶつかって失敗し、戻って0.9.0を試すと全部の条件に合う組み合わせが決まる様子を表した図")



# ---------------------------------------------------------------- 010 レガシーコードを安全に変える
def l010():
    d = json.loads((ANS / "A01-PROG-010/experiment/legacy.json").read_text(encoding="utf-8"))

    # 1. 安全に変える手順（figlib）
    f = Fig(980, 400, "古いコードを安全に変える：記録してから、小さく変えて、毎回比べる")
    steps = [("① 動きを記録", "たくさんの入力の\n出力・例外・書き出し", C.MUSTARD_L, C.MUSTARD),
             ("② 継ぎ目を作る", "時刻・乱数・ファイルを\n外から差しかえる", C.WHITE, C.GRAY_D),
             ("③ 1つだけ変える", "関数を1つ取り出す\n名前を付ける", C.WHITE, C.GRAY_D),
             ("④ 記録と比べる", "違いが0件なら\n次の1つへ", C.TEAL_L, C.TEAL)]
    for i, (t, sub, fill, st) in enumerate(steps):
        x = 30 + i * 240
        f.box(x, 80, 200, 90, t, fill=fill, stroke=st, size=14)
        for j, line in enumerate(sub.split("\n")):
            f.text(x + 100, 145 + j * 15, line, size=10.5, color=C.GRAY_D)
        if i < 3:
            f.arrow(x + 200, 125, x + 240, 125)
    f.arrow(850, 170, 850, 215, color=C.TEAL)
    f.line(850, 215, 610, 215, color=C.TEAL)
    f.arrow(610, 215, 610, 170, color=C.TEAL)
    f.text(730, 235, "繰り返す", size=11, color=C.TEAL)
    f.rect(30, 270, 440, 100, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(250, 302, "動きを変える（バグを直す）のは別の一歩", size=13, weight="bold")
    f.text(250, 330, "直す理由を決め、記録を意図して更新する", size=11, color=C.GRAY_D)
    f.text(250, 348, "（書き直しと同時にしない）", size=11, color=C.GRAY_D)
    f.rect(510, 270, 440, 100, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(730, 302, "違いが出たら", size=13, weight="bold")
    f.text(730, 330, "その一歩を戻す。小さく変えていれば、", size=11, color=C.GRAY_D)
    f.text(730, 348, "どこで変わったかがすぐ分かる", size=11, color=C.GRAY_D)
    f.save(OUT / "legacy-steps.svg", "動きを記録し、継ぎ目を作り、1つだけ変えて記録と比べることを繰り返し、動きを変える修正は別の一歩にする手順を表した図")

    # 2. 関数の形（matplotlib）
    plt = mpl_setup()
    old, new = d["metrics_legacy"], d["metrics_new"]
    names = ["calc_invoice（古い）"] + [f"{k}" for k in new]
    lines = [old["calc_invoice"]["lines"]] + [v["lines"] for v in new.values()]
    depths = [old["calc_invoice"]["depth"]] + [v["depth"] for v in new.values()]
    colors = [C.CORAL] + [C.TEAL] * len(new)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    a1.barh(range(len(names)), lines, color=colors)
    a2.barh(range(len(names)), depths, color=colors)
    for i, (l, dp) in enumerate(zip(lines, depths)):
        a1.text(l + 1, i, str(l), va="center", fontsize=8.5)
        a2.text(dp + 0.08, i, str(dp), va="center", fontsize=8.5)
    a1.set_yticks(range(len(names)), names, fontsize=8.5)
    a1.invert_yaxis()
    a1.set_title("行の数", loc="left", fontsize=10)
    a2.set_title("入れ子の深さ", loc="left", fontsize=10)
    a1.set_xlim(0, 90)
    a2.set_xlim(0, 6.5)
    fig.suptitle("同じ動きのまま、1つの大きな関数を小さな関数に分けた（記録との違い 0件）", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "legacy-shape.svg")

    # 3. 安全網の強さ（matplotlib）
    cv, mu = d["coverage"], d["mutation"]
    fig, ax = plt.subplots(figsize=(9.5, 2.5))
    rows = [(f"入力 {d['cases']:,} 件", mu["killed_full_2000"]), (f"少なくした入力 {cv['minimized_inputs']} 件", mu["killed_minimized"])]
    ax.barh(range(2), [r[1] for r in rows], color=[C.TEAL, C.MUSTARD])
    for i, r in enumerate(rows):
        ax.text(r[1] + 0.8, i, f"{r[1]} / {mu['total']}", va="center", fontsize=9)
    ax.set_yticks(range(2), [r[0] for r in rows], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_title(f"古いコードを1か所ずつ変えた{mu['total']}個のうち、記録が気づいた数（行のカバレッジはどちらも {cv['stmts_hit']}/{cv['stmts']} 行）",
                 loc="left", fontsize=10)
    ax.set_xlim(0, 80)
    fig.tight_layout()
    mpl_save(fig, OUT / "legacy-net.svg")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
