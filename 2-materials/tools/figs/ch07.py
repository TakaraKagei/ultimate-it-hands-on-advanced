"""07章の図を作る。 python 2-materials/tools/figs/ch07.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/07-db/img"
ANS = ROOT / "2-materials/answers/advanced/db"
WS = ROOT / "1-workspace/07-db"


# ---------------------------------------------------------------- 001 実行計画を読む
def l001():
    sys.path.insert(0, str(ANS / "A01-DB-001"))
    import plan as P

    plans = WS / "01-explain/plans"
    res = json.loads((plans / "results.json").read_text(encoding="utf-8"))

    # 1. 計画の木の読み方（統計が古いときの計画）
    top = P.load(plans / "campaign_stale.json")
    ns = P.nodes(top)
    total = top["Execution Time"]
    f = Fig(980, 470, f"実行計画は下から上へ読む（統計が古いときの計画、合計 {total / 1000:.1f} 秒）")
    pos = {0: (60, 70), 1: (60, 150), 2: (60, 250), 3: (420, 250), 4: (420, 330), 5: (420, 400)}
    names = {0: "Aggregate（集計）", 1: "Nested Loop（総当たりでつなぐ）", 2: "Index Scan on campaigns",
             3: "Materialize（覚えて繰り返す）", 4: "Gather（並列の結果を集める）", 5: "Seq Scan on orders"}
    for n in ns:
        x, y = pos[n["id"]]
        hot = n["self_ms"] > total * 0.3
        f.rect(x, y, 300, 52, fill=C.CORAL_L if hot else C.WHITE, stroke=C.CORAL if hot else C.GRAY_D)
        f.text(x + 12, y + 21, names[n["id"]], size=12.5, anchor="start", weight="bold")
        loops = f"　×{n['loops']:,}回" if n["loops"] > 1 else ""
        f.text(x + 12, y + 41, f"見積もり {P.num(n['est_rows'])} 行 → 実際 {P.num(n['rows'])} 行{loops}", size=11,
               anchor="start", color=C.CORAL if P.misestimate(n) >= 10 else C.INK)
        w = max(2, 150 * n["self_ms"] / total)
        f.rect(x + 310, y + 14, w, 22, fill=C.CORAL if hot else C.GRAY, stroke="none", rx=3)
        f.text(x + 316 + w, y + 30, f"{n['self_ms'] / 1000:.1f} 秒" if n["self_ms"] > 100 else f"{n['self_ms']:.0f} ms",
               size=11, anchor="start")
    f.arrow(210, 150, 210, 124)
    f.arrow(210, 250, 210, 204)
    f.arrow(570, 250, 330, 204)
    f.arrow(570, 330, 570, 304)
    f.arrow(570, 400, 570, 384)
    f.note(60, 330, 320, 110,
           "① いちばん下（Seq Scan）で、見積もり 1 行が\n実際は 2万6千行（×3つのプロセス）\n"
           "② 1行ならと選んだ「総当たり」が\n4,000 × 80,000 組を比べた\n③ 時間は上の2つ（赤）に出る", size=11.5)
    f.save(OUT / "explain-tree.svg", "統計が古いときの実行計画の木。各節に見積もりと実際の行の数、自分の時間の棒がある。いちばん下のSeq Scanは見積もり1行が実際は2万6千行。上のNested LoopとMaterializeが重い")

    # 2. 手を入れるたびの時間（対数の目盛り）
    plt = mpl_setup()
    rows = [("店の1週間：索引なし", res["store_week_before"], C.GRAY),
            ("店の1週間：ordered_at に索引", res["store_week_time_index"], C.MUSTARD),
            ("店の1週間：(store_id, ordered_at) に索引", res["store_week_after"], C.TEAL),
            ("1日：列を ::date で包む", res["day_func"], C.CORAL),
            ("1日：列を範囲で比べる", res["day_range"], C.TEAL),
            ("キャンペーン：統計が古い", res["campaign_stale"], C.CORAL),
            ("キャンペーン：ANALYZE のあと", res["campaign_analyzed"], C.TEAL)]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.barh(range(len(rows)), [r[1] for r in rows], color=[r[2] for r in rows])
    for i, (_, v, _) in enumerate(rows):
        ax.text(v * 1.15, i, f"{v:,.2f} ms" if v < 1000 else f"{v / 1000:.1f} 秒", va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(0.3, 80000)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("実行の時間（ミリ秒、目盛りは10倍ずつ）", fontsize=9)
    ax.set_title("同じ答えでも、計画しだいで時間は何百倍も変わる（orders 120万件）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "explain-times.svg")

    # 3. 見積もりから計画が決まる
    f = Fig(980, 340, "計画は「何行ありそうか」の見積もりで決まる。見積もりは統計（ANALYZE で取る）から")
    for k, (title, est, choice, act, ms, col, fill) in enumerate([
        ("統計が古い（新しいレジの注文が統計にない）", "status = 'pending' は 1 行だろう", "1行なら総当たり（Nested Loop）が安い",
         "実際は 8万行 → 3億2千万組を比べる", f"{res['campaign_stale'] / 1000:.1f} 秒", C.CORAL, C.CORAL_L),
        ("ANALYZE で統計を取り直した", "pending は 約8万行（統計の見本から）",
         "店ごとに索引で引き、結果を覚える（Memoize）", "実際も 8万行 → 必要な行だけ読む", f"{res['campaign_analyzed']:.0f} ms", C.TEAL, C.TEAL_L)]):
        y = 70 + k * 130
        f.text(30, y + 8, title, size=13, anchor="start", weight="bold", color=col)
        for j, (s, w) in enumerate([(est, 230), (choice, 280), (act, 250)]):
            x = 30 + [0, 250, 550][j]
            f.rect(x, y + 22, w, 58, fill=fill, stroke=col)
            f.text(x + w / 2, y + 56, s, size=11.5)
            if j < 2:
                f.arrow(x + w, y + 51, x + [250, 300][j], y + 51)
        f.text(900, y + 58, ms, size=20, weight="bold", color=col)
    f.text(30, 325, "見積もり（行の数）・計画の選び方・実際の行の数を、EXPLAIN (ANALYZE) は並べて見せてくれる", size=11.5,
           anchor="start", color=C.GRAY_D)
    f.save(OUT / "explain-stats.svg", "統計が古いときは1行と見積もって総当たりの計画を選び16秒かかり、"
           "ANALYZEのあとは正しい見積もりで索引を使う計画を選び30ミリ秒で終わる、という2つの流れを並べた図")


# ---------------------------------------------------------------- 002 B木を作る
def l002():
    sys.path.insert(0, str(ANS / "A01-DB-002"))
    import random

    from btree import BPlusTree

    d = json.loads((ANS / "A01-DB-002/experiment/btree.json").read_text(encoding="utf-8"))

    # 1. B+木の形（鍵 1〜30、max_keys 4、混ぜた順に入れる）
    keys = list(range(1, 31))
    random.Random(4).shuffle(keys)
    t = BPlusTree(4)
    for k in keys:
        t.insert(k, None)
    rows, row = [], [t.root]
    while row:
        rows.append(row)
        row = [c for n in row if not n.leaf for c in n.children]
    f = Fig(980, 400, f"B+木：根から葉まで同じ段の数。葉は右どなりとつながる（鍵 30個、1つの節に4個まで）")
    pos = {}
    for depth, row in enumerate(rows):
        w = min(126, 940 / len(row) - 8)
        gap = (940 - len(row) * w) / len(row)
        for j, n in enumerate(row):
            x = 20 + gap / 2 + j * (w + gap)
            y = 70 + depth * 105
            pos[id(n)] = (x, y, w)
            leaf = n.leaf
            f.rect(x, y, w, 34, fill=C.TEAL_L if leaf else C.MUSTARD_L, stroke=C.TEAL if leaf else C.MUSTARD)
            f.text(x + w / 2, y + 22, " ".join(str(k) for k in n.keys), size=12 if w > 90 else 10.5, mono=True)
    for row in rows:
        for n in row:
            if not n.leaf:
                x, y, w = pos[id(n)]
                for c in n.children:
                    cx, cy, cw = pos[id(c)]
                    f.line(x + w / 2, y + 34, cx + cw / 2, cy, color=C.GRAY_D, sw=1.2)
            elif n.next is not None:
                x, y, w = pos[id(n)]
                nx, ny, nw = pos[id(n.next)]
                f.arrow(x + w, y + 17, nx, ny + 17, color=C.TEAL, sw=1.3)
    last = 70 + (len(rows) - 1) * 105
    f.text(490, last + 70, f"高さ {t.height()}：どの鍵も {t.height()} 個の節を読めば見つかる。範囲は、最初の葉から右へたどる", size=12.5)
    f.text(490, last + 94, "PostgreSQL の索引は1ページ 8KB。1つの節に数百個の鍵が入るので、100万件でも 3段", size=12.5,
           color=C.GRAY_D)
    f.save(OUT / "btree-shape.svg", f"鍵30個を入れたB+木を段ごとに描いた図。高さは{t.height()}で、"
           "いちばん下の葉は左から右へ矢印でつながる")

    # 2. 分けかた
    f = Fig(980, 310, "あふれたら分ける：葉は右の最初の鍵を親に写し、内側の節は真ん中の鍵を親へ動かす")
    def keys_box(x, y, ks, fill, stroke, hot=None):
        w = 26 * len(ks) + 16
        f.rect(x, y, w, 34, fill=fill, stroke=stroke)
        for i, k in enumerate(ks):
            f.text(x + 21 + 26 * i, y + 22, str(k), size=13, mono=True, color=C.CORAL if k == hot else C.INK,
                   weight="bold" if k == hot else "normal")
        return w
    keys_box(30, 90, [1, 2, 3, 4], C.TEAL_L, C.TEAL)
    f.text(95, 75, "葉（4個まで）", size=11.5)
    f.arrow(150, 107, 205, 107)
    f.text(178, 140, "5 を入れる", size=11)
    keys_box(210, 90, [1, 2, 3, 4, 5], C.CORAL_L, C.CORAL, hot=5)
    f.text(282, 75, "5個であふれた", size=11.5, color=C.CORAL)
    f.arrow(360, 107, 410, 107)
    keys_box(470, 60, [3], C.MUSTARD_L, C.MUSTARD, hot=3)
    keys_box(420, 150, [1, 2], C.TEAL_L, C.TEAL)
    keys_box(510, 150, [3, 4, 5], C.TEAL_L, C.TEAL, hot=3)
    f.line(490, 94, 450, 150, color=C.GRAY_D)
    f.line(490, 94, 550, 150, color=C.GRAY_D)
    f.arrow(484, 167, 510, 167, color=C.TEAL, sw=1.3)
    f.text(500, 225, "左に 5 // 2 = 2 個。右の最初の 3 を親に写す", size=11.5)
    f.text(500, 245, "（3 は葉にも残る）", size=11.5, color=C.GRAY_D)
    keys_box(680, 90, [3, 5, 7, 9, 11], C.CORAL_L, C.CORAL, hot=7)
    f.text(752, 75, "内側の節があふれた", size=11.5, color=C.CORAL)
    keys_box(745, 150, [7], C.MUSTARD_L, C.MUSTARD, hot=7)
    keys_box(680, 215, [3, 5], C.MUSTARD_L, C.MUSTARD)
    keys_box(800, 215, [9, 11], C.MUSTARD_L, C.MUSTARD)
    f.line(765, 184, 715, 215, color=C.GRAY_D)
    f.line(765, 184, 830, 215, color=C.GRAY_D)
    f.arrow(752, 126, 760, 148, color=C.CORAL)
    f.text(790, 268, "真ん中の 7 は親へ動く（子には残らない）", size=11.5)
    f.text(790, 288, "根が分かれると、木が1段高くなる", size=11.5, color=C.GRAY_D)
    f.save(OUT / "btree-split.svg", "葉が5個であふれると2個と3個に分け、右の最初の鍵3を親に写す様子と、"
           "内側の節があふれると真ん中の鍵7を親へ動かす様子を並べた図")

    # 3. 入れる順と詰まり具合・更新で増える索引
    plt = mpl_setup()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1.25, 1]})
    fl = d["fill_100k"]
    pk = d["postgres"]["keys"]
    labels = ["自作：順番に入れる", "自作：順番＋右に寄せて分ける", "自作：混ぜた順", "PG：連番 bigint", "PG：UUID v7", "PG：UUID v4"]
    vals = [fl["sequential/BPlusTree"]["utilization"] * 100, fl["sequential/RightHeavyTree"]["utilization"] * 100,
            fl["random/BPlusTree"]["utilization"] * 100, pk["連番 bigint"]["leaf_density"],
            pk["UUID v7"]["leaf_density"], pk["UUID v4"]["leaf_density"]]
    cols = [C.CORAL, C.TEAL, C.MUSTARD, C.TEAL, C.TEAL, C.MUSTARD]
    a1.barh(range(6), vals, color=cols)
    for i, v in enumerate(vals):
        a1.text(v + 1, i, f"{v:.0f}%", va="center", fontsize=9)
    a1.set_yticks(range(6), labels, fontsize=9)
    a1.invert_yaxis()
    a1.set_xlim(0, 112)
    a1.set_xlabel("葉の詰まり具合（%）", fontsize=9)
    a1.set_title("入れる順で、葉の詰まり具合が変わる", loc="left", fontsize=10)
    up = d["postgres"]["update"]
    steps = list(up)
    a2.bar(range(4), [up[s]["mb"] for s in steps], color=[C.TEAL, C.CORAL, C.CORAL, C.TEAL])
    for i, s in enumerate(steps):
        a2.text(i, up[s]["mb"] + 0.4, f"{up[s]['mb']} MB\n詰まり {up[s]['leaf_density']:.0f}%", ha="center", fontsize=8.5)
    a2.set_xticks(range(4), steps, fontsize=9)
    a2.set_ylim(0, 27)
    a2.set_ylabel("主キーの索引の大きさ（MB）", fontsize=9)
    a2.set_title("50万行を全部更新したときの索引（PG）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "btree-fill.svg")


# ---------------------------------------------------------------- 003 ウィンドウ関数とWITH
def l003():
    d = json.loads((ANS / "A01-DB-003/experiment/window.json").read_text(encoding="utf-8"))

    # 1. 窓（パーティション・並び・枠）
    f = Fig(980, 410, "ウィンドウ関数：行を減らさずに、まわりの行を見て計算する")
    days = ["12-01", "12-02", "12-03", "12-03", "12-04", "12-05", "12-06", "12-07", "12-08"]
    vals = [5, 4, 3, 6, 2, 7, 4, 5, 3]
    cur = 3
    x0, w = 120, 88
    f.text(60, 92, "並び →", size=11.5, color=C.GRAY_D)
    for i, (dd, v) in enumerate(zip(days, vals)):
        x = x0 + i * w
        f.rect(x, 70, w - 8, 44, fill=C.CORAL_L if i == cur else C.WHITE, stroke=C.CORAL if i == cur else C.GRAY_D)
        f.text(x + (w - 8) / 2, 88, dd, size=11.5, mono=True)
        f.text(x + (w - 8) / 2, 106, f"売上 {v}", size=11)
    f.text(x0 + cur * w + 40, 136, "今の行", size=11, color=C.CORAL)
    # ROWS 2 preceding
    f.rect(x0 + (cur - 2) * w - 4, 152, 3 * w, 34, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(x0 + (cur - 2) * w + 1.5 * w - 4, 174, "2行前から今の行まで", size=11.5)
    f.text(x0 + (cur + 1) * w + 10, 174, "← rows between 2 preceding and current row（3行）", size=11.5, anchor="start", color=C.TEAL)
    f.text(20, 174, "行の枠", size=12, anchor="start", weight="bold", color=C.TEAL)
    # default RANGE with peers
    f.rect(x0 - 4, 200, 4 * w, 34, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(x0 + 2 * w - 4, 222, "order by だけの既定の枠：最初から、同じ日の行まで", size=11.5)
    f.text(20, 222, "既定の枠", size=12, anchor="start", weight="bold", color=C.MUSTARD)
    f.text(x0 + 4 * w + 10, 222, "← 12-03 の2行はどちらも同じ累計 18", size=11.5, anchor="start", color=C.CORAL)
    # partition
    f.rect(x0 - 4, 248, 9 * w, 34, fill=C.WHITE, stroke=C.GRAY_D, dash="5,4")
    f.text(x0 + 4.5 * w - 4, 270, "partition by store_id：店ごとに、ここまでを1つの窓のまとまりにする", size=11.5)
    f.text(20, 270, "区切り", size=12, anchor="start", weight="bold", color=C.GRAY_D)
    f.note(120, 305, 760, 80,
           "group by は行をまとめて1行にする。ウィンドウ関数は、どの行も残したまま、窓の中の行で計算した値を横に足す。\n"
           "書き方：関数(列) over (partition by 区切り order by 並び rows between 始まり and 終わり)\n"
           "累計・前日比・順位・移動平均は、どれも「今の行から見て、どの行を窓に入れるか」の違い", size=11.5)
    f.save(OUT / "window-frame.svg", "日ごとの売上の行の並びの上に、今の行から2行前までの行の枠と、"
           "既定の枠（最初から同じ日の行まで）、店ごとの区切りを重ねた図")

    # 2. 速さ
    plt = mpl_setup()
    nv = d["postgres"]["naive"]
    pairs = [("累計", "running_total"), ("店ごとの上位3つ", "top3"), ("7日の移動平均", "moving_avg")]
    fig, ax = plt.subplots(figsize=(10, 3.0))
    ys, labels = [], []
    for i, (lab, key) in enumerate(pairs):
        other = [k for k in nv if k.startswith(key + "/") and not k.endswith("window")][0]
        for j, (k, col) in enumerate([(key + "/window", C.TEAL), (other, C.CORAL)]):
            y = i * 2.6 + j
            ax.barh(y, nv[k]["ms"], color=col)
            ax.text(nv[k]["ms"] * 1.12, y, f"{nv[k]['ms']:,.1f} ms", va="center", fontsize=9)
            ys.append(y)
            labels.append(f"{lab}：" + ("ウィンドウ関数" if j == 0 else ("自分自身とつなぐ" if "self" in k else "行ごとの副問い合わせ")))
    ax.set_yticks(ys, labels, fontsize=9)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(1, 20000)
    ax.set_xlabel("サーバーの中での実行の時間（ミリ秒、目盛りは10倍ずつ）", fontsize=9)
    sz = d["postgres"]["sizes"]
    ax.set_title(f"同じ答えを、ウィンドウ関数なら1回の並べ替えで（日の売上 {sz['daily_sales']:,} 行・品物の売上 {sz['product_sales']:,} 行）",
                 loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "window-speed.svg")

    # 3. 問い合わせが処理される順
    f = Fig(980, 250, "SQL は、書いた順ではなく、この順に処理される（考え方の上の順）")
    steps = [("FROM・JOIN", "表をつなぐ"), ("WHERE", "行を選ぶ"), ("GROUP BY", "まとめる"), ("HAVING", "まとめを選ぶ"),
             ("ウィンドウ関数", "窓で計算"), ("SELECT", "列を決める"), ("ORDER BY", "並べる"), ("LIMIT", "数を絞る")]
    for i, (a, b) in enumerate(steps):
        x = 20 + i * 120
        hot = a == "ウィンドウ関数"
        f.rect(x, 80, 104, 66, fill=C.TEAL_L if hot else C.WHITE, stroke=C.TEAL if hot else C.GRAY_D)
        f.text(x + 52, 108, a, size=12 if len(a) < 8 else 11, weight="bold")
        f.text(x + 52, 130, b, size=11)
        if i:
            f.arrow(x - 16, 113, x - 2, 113)
    f.text(490, 190, "ウィンドウ関数の結果で行を選びたいときは、WITH（または副問い合わせ）で一度包み、外側で選ぶ", size=12)
    f.text(490, 214, "WITH は、問い合わせに名前を付けて、次の問い合わせから表のように使う書き方", size=11.5, color=C.GRAY_D)
    f.save(OUT / "window-order.svg", "SQLが処理される順を、FROM・WHERE・GROUP BY・HAVING・ウィンドウ関数・SELECT・ORDER BY・LIMITの"
           "8つの箱で左から右に並べた図")


# ---------------------------------------------------------------- 004 ロックとデッドロック
def l004():
    d = json.loads((ANS / "A01-DB-004/experiment/lock.json").read_text(encoding="utf-8"))

    # 1. なくなる更新と、1文で減らす
    f = Fig(980, 430, "同じ在庫を2人が同時に減らす：読んでから書くと、1つ分がなくなる")
    def lane(y, label):
        f.text(30, y + 22, label, size=12.5, anchor="start", weight="bold")
        f.line(110, y + 22, 940, y + 22, color=C.GRAY, dash="4,4")
    lu = d["lost_update"]
    f.text(490, 72, "読んで、アプリで計算して、書く（READ COMMITTED）", size=12.5, weight="bold", color=C.CORAL)
    lane(90, "A"); lane(150, "B")
    steps = [(120, 90, f"在庫を読む：{lu['read_by_both'][0]}", C.WHITE, 140),
             (270, 150, f"在庫を読む：{lu['read_by_both'][1]}", C.WHITE, 140),
             (420, 90, "stock = 4 と書く", C.TEAL_L, 140), (570, 150, "stock = 4 と書く（A を待つ）", C.MUSTARD_L, 200),
             (640, 90, "確定", C.TEAL_L, 90), (790, 150, "確定", C.TEAL_L, 90)]
    for x, y, t, col, w in steps:
        f.rect(x, y + 6, w, 32, fill=col, stroke=C.GRAY_D)
        f.text(x + w / 2, y + 27, t, size=11)
    f.text(870, 216, f"結果：{lu['final']}（本当は {lu['expected']}）", size=12.5, color=C.CORAL, weight="bold")
    au = d["atomic_update"]
    f.text(490, 250, "1文で減らす：update item set stock = stock - 1", size=12.5, weight="bold", color=C.TEAL)
    lane(268, "A"); lane(328, "B")
    for x, y, t, col, w in [(120, 268, "stock − 1（5→4）", C.TEAL_L, 140),
                            (270, 328, "stock − 1 …行のロックを待つ", C.MUSTARD_L, 200),
                            (490, 268, "確定", C.TEAL_L, 90), (600, 328, "4 を読み直して 3", C.TEAL_L, 150),
                            (770, 328, "確定", C.TEAL_L, 90)]:
        f.rect(x, y + 6, w, 32, fill=col, stroke=C.GRAY_D)
        f.text(x + w / 2, y + 27, t, size=11)
    f.text(870, 400, f"結果：{au['final']}", size=12.5, color=C.TEAL, weight="bold")
    f.save(OUT / "lock-lost.svg", "2人が同時に在庫5を読み、どちらも4と書いて結果が4になる流れと、"
           "1文で減らすとBが行のロックを待ってから読み直し、結果が3になる流れを比べた図")

    # 2. デッドロック
    dl = d["deadlock"]["errors"][0]
    f = Fig(980, 390, "デッドロック：お互いが、相手の持つロックを待つ")
    for x, name, col in [(170, "A", C.TEAL_L), (650, "B", C.CORAL_L)]:
        f.rect(x, 90, 160, 60, fill=col, stroke=C.GRAY_D)
        f.text(x + 80, 126, f"トランザクション {name}", size=13, weight="bold")
    for x, row in [(170, "行1（ケーキ）"), (650, "行2（シュトーレン）")]:
        f.rect(x + 20, 230, 120, 44, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(x + 80, 257, row, size=11.5)
    f.arrow(250, 150, 250, 228, color=C.TEAL)
    f.text(262, 195, "① 持っている", size=11, anchor="start", color=C.TEAL)
    f.arrow(730, 150, 730, 228, color=C.CORAL)
    f.text(742, 195, "② 持っている", size=11, anchor="start", color=C.CORAL)
    f.arrow(330, 140, 690, 236, color=C.TEAL, dash="6,4")
    f.text(470, 160, "③ 行2 を待つ", size=11.5, color=C.TEAL)
    f.arrow(650, 140, 290, 236, color=C.CORAL, dash="6,4")
    f.line(470, 278, 470, 200, color=C.CORAL, dash="2,3")
    f.text(470, 290, "④ 行1 を待つ → 輪ができる", size=11.5, color=C.CORAL)
    f.note(120, 310, 740, 56,
           f"PostgreSQL は、待ちが deadlock_timeout（既定 {d['deadlock_timeout']}）を超えると輪を探し、1つを中止する\n"
           f"測った結果：{dl[0]} が {dl[1]}（{dl[2]}）で {dl[3]} 秒後に中止。どちらが中止されるかは決められない", size=11.5)
    f.save(OUT / "lock-deadlock.svg", "トランザクションAが行1、Bが行2を持ち、Aが行2を、Bが行1を待って輪になる図。"
           "PostgreSQLは1秒待ったあとに輪を見つけ、片方を中止する")

    # 3. 分離レベル（当番の例）と、同時に数を増やす
    plt = mpl_setup()
    c = d["counter"]
    labels = {"read_then_write": "読んで計算して書く", "atomic": "1文で n = n + 1", "serializable_retry": "SERIALIZABLE＋やり直し"}
    fig, ax = plt.subplots(figsize=(10, 2.6))
    for i, k in enumerate(["read_then_write", "atomic", "serializable_retry"]):
        v = c[k]
        col = C.CORAL if v["final"] != v["expected"] else C.TEAL
        ax.barh(i, v["final"], color=col)
        extra = f"（やり直し {v['retries']} 回）" if v["retries"] else ""
        ax.text(v["final"] + 3, i, f"{v['final']} / {v['expected']}　{v['sec']} 秒{extra}", va="center", fontsize=9)
    ax.set_yticks(range(3), [labels[k] for k in ["read_then_write", "atomic", "serializable_retry"]], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 330)
    ax.set_xlabel("最後の数（4つの接続が50回ずつ1を足す。正しくは200）", fontsize=9)
    ax.set_title("同時に数を増やす：書き方で、最後の数が変わる", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "lock-counter.svg")

    f = Fig(980, 300, "当番は少なくとも1人：2人が同時に「もう1人いるから」と休む")
    rr, sz = d["skew_repeatable_read"], d["skew_serializable"]
    for y, title, res, col in [(80, "REPEATABLE READ", f"どちらも確定 → 当番 {rr['on_duty_after']} 人", C.CORAL),
                               (170, "SERIALIZABLE", f"あとの1つが 40001 で失敗 → 当番 {sz['on_duty_after']} 人", C.TEAL)]:
        f.text(30, y + 30, title, size=12.5, anchor="start", weight="bold", color=col)
        f.rect(230, y + 8, 220, 40, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(340, y + 33, f"A：当番を数える {res and rr['seen'][0]}人 → 山田を休み", size=11)
        f.rect(470, y + 8, 220, 40, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(580, y + 33, f"B：当番を数える {rr['seen'][1]}人 → 佐藤を休み", size=11)
        f.text(710, y + 33, res, size=11.5, anchor="start", color=col, weight="bold")
    f.text(490, 272, "違う行を書くので、行のロックはぶつからない。読んだ前提が崩れることを見張るのが SERIALIZABLE", size=11.5,
           color=C.GRAY_D)
    f.save(OUT / "lock-skew.svg", "当番2人のうち、AとBがそれぞれ当番を2人と数えて別々の人を休みにする例。"
           "REPEATABLE READでは当番が0人になり、SERIALIZABLEでは片方が失敗して1人残る")


# ---------------------------------------------------------------- 005 MVCCを作る
def l005():
    d = json.loads((ANS / "A01-DB-005/experiment/mvcc.json").read_text(encoding="utf-8"))
    v = d["postgres"]["versions"]

    # 1. ページの中の版と、だれに何が見えるか
    f = Fig(980, 440, "更新は上書きしない：ページの中に、版が並ぶ（PostgreSQL で見た実際の値）")
    f.text(40, 80, "表 acct のページ 0（heap_page_items）", size=12, anchor="start", weight="bold")
    heads = ["行の場所", "xmin（作った）", "xmax（消した）", "中身"]
    xs = [40, 150, 290, 430]
    for x, h in zip(xs, heads):
        f.text(x + 4, 108, h, size=11, anchor="start", color=C.GRAY_D)
    vals = {1: "本店 1000", 2: "本店 1200", 3: "駅前店 500"}
    for i, it in enumerate(v["page"]):
        y = 120 + i * 46
        dead = it["xmax"] != 0
        f.rect(36, y, 520, 38, fill=C.GRAY if False else (C.MUSTARD_L if dead else C.TEAL_L), stroke=C.GRAY_D)
        for x, t in zip(xs, [f"(0,{it['lp']})", it["xmin"], it["xmax"] or "0", vals[it["lp"]]]):
            f.text(x + 4, y + 25, str(t), size=12, anchor="start", mono=x < 430)
    f.text(40, 275, f"B（{v['b_xid']}）が 1000 → 1200 に更新：古い版の xmax に {v['b_xid']} を入れ、新しい版 (0,2) を足す", size=11,
           anchor="start")
    f.text(40, 296, f"C（{v['c_xid_committed']}）は B より後に始まり、先に確定して 駅前店 を足した", size=11, anchor="start")
    # snapshots
    sx = 600
    f.text(sx, 80, "スナップショット（xmin:xmax:動いている番号）", size=12, anchor="start", weight="bold")
    snaps = [("A（B より前）", v["a_snapshot"], "本店 1000 だけ"),
             ("C（B の確定前）", v["snapshot_while_b_active"], "本店 1000 と 駅前店"),
             ("B の確定後の人", "—", "本店 1200 と 駅前店")]
    for i, (who, sn, sees) in enumerate(snaps):
        y = 100 + i * 66
        f.rect(sx, y, 350, 56, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(sx + 10, y + 22, f"{who}　{sn}", size=11.5, anchor="start", mono=False)
        f.text(sx + 10, y + 44, f"見える：{sees}", size=11.5, anchor="start", color=C.TEAL)
    f.note(40, 330, 910, 86,
           "見えるかどうかは、版の xmin と xmax が、自分のスナップショットから見て確定しているかで決まる\n"
           "・xmin が確定済み（かつ自分のスナップショットより前）なら、作られたことが見える\n"
           "・xmax が 0、または xmax がまだ確定していない（自分から見て）なら、消されていない\n"
           "読む人は古い版を読むので、書く人を待たない。書く人も、読む人を待たない", size=11.5)
    f.save(OUT / "mvcc-versions.svg", "PostgreSQLのページの中に、本店1000（xmaxに更新した番号）、本店1200、駅前店500の3つの版が並ぶ図。"
           "右に、スナップショットごとに見える版を書いた")

    # 2. 番号の線
    sxmin, sxmax, _ = v["snapshot_while_b_active"].split(":")
    sxmin, sxmax = int(sxmin), int(sxmax)
    f = Fig(980, 260, f"スナップショット {v['snapshot_while_b_active']} から見た、トランザクションの番号")
    nums = list(range(sxmin - 4, sxmin + 5))
    x0, w = 90, 92
    for i, n in enumerate(nums):
        x = x0 + i * w
        if n == sxmin:
            col, lab = C.MUSTARD_L, "動いている"
        elif n < sxmax:
            col, lab = C.TEAL_L, "終わった"
        else:
            col, lab = C.CORAL_L, "見えない"
        f.rect(x, 90, w - 8, 50, fill=col, stroke=C.GRAY_D)
        f.text(x + (w - 8) / 2, 113, str(n), size=12.5, mono=True)
        f.text(x + (w - 8) / 2, 132, lab, size=10.5)
    xi = nums.index(sxmin)
    xa = nums.index(sxmax)
    f.arrow(x0 + xi * w + 42, 180, x0 + xi * w + 42, 144, color=C.GRAY_D)
    f.text(x0 + xi * w + 42, 198, f"xmin = {sxmin}（いちばん古い、動いている番号）", size=11.5)
    f.arrow(x0 + xa * w + 42, 212, x0 + xa * w + 42, 144, color=C.CORAL)
    f.text(x0 + xa * w + 52, 232, f"xmax = {sxmax}（終わったいちばん大きい番号 + 1）。ここから右は見えない", size=11.5,
           color=C.CORAL, anchor="end")
    f.save(OUT / "mvcc-snapshot.svg", "トランザクションの番号を左から並べて色分けした図。xminより前と、そのすぐ後の1つは終わった番号。xminは動いている番号。xmaxから右は見えない")

    # 3. 表の大きさ
    plt = mpl_setup()
    g = d["postgres"]["growth"]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    xs_ = list(range(len(g["no_vacuum"])))
    ax.plot(xs_, g["no_vacuum"], marker="o", color=C.CORAL, label="VACUUM しない")
    ax.plot(xs_, g["vacuum_each"], marker="o", color=C.TEAL, label="毎回 VACUUM")
    ax.scatter([len(g["vacuum_full_end"]) - 1], [g["vacuum_full_end"][-1]], color=C.MUSTARD, zorder=3, s=60,
               label=f"最後に VACUUM FULL（{g['vacuum_full_sec']} 秒。そのあいだ表を全部ロック）")
    for x, y in zip(xs_, g["no_vacuum"]):
        ax.text(x, y + 4, f"{y}", ha="center", fontsize=8.5)
    ax.text(len(g["vacuum_each"]) - 1, g["vacuum_each"][-1] + 4, f"{g['vacuum_each'][-1]}", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(g["vacuum_full_end"])), [f"{i} 回" for i in range(len(g["vacuum_full_end"]) - 1)] + ["FULL"])
    ax.set_xlabel("20万行の全部を更新した回数", fontsize=9)
    ax.set_ylabel("表の大きさ（MB）", fontsize=9)
    ax.set_ylim(0, 125)
    ax.legend(fontsize=8.5, loc="upper left", frameon=False)
    ax.set_title("更新のたびに版が増える：VACUUM は場所を使い回せるようにし、FULL は詰め直す", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "mvcc-growth.svg")


# ---------------------------------------------------------------- 006 止めずに表を変える
def l006():
    d = json.loads((ANS / "A01-DB-006/experiment/migrate.json").read_text(encoding="utf-8"))
    ddl = {e["sql"]: e for e in d["ddl"]["ddl"]}

    # 1. ロックの表
    f = Fig(980, 520, f"表を変える文の重さ（PostgreSQL 18・{d['ddl']['rows']:,} 行の表で測った）")
    cols = [("文の例", 40), ("取るロック", 430), ("読む人", 640), ("書く人", 720), ("書き直し", 800), ("時間", 880)]
    for t, x in cols:
        f.text(x, 82, t, size=11.5, anchor="start", weight="bold", color=C.GRAY_D)
    rows_ = [
        ("add column note text", "alter table orders_m add column note text"),
        ("add column points int default 0", "alter table orders_m add column points int default 0"),
        ("add column … default gen_random_uuid()", "alter table orders_m add column token uuid default gen_random_uuid()"),
        ("alter column member_id type bigint", "alter table orders_m alter column member_id type bigint"),
        ("alter column code type varchar(50)（20 から）", "alter table orders_m alter column code type varchar(50)"),
        ("alter column total set not null", "alter table orders_m alter column total set not null"),
        ("add constraint … check (…) not valid", "alter table orders_m add constraint total_nn check (total is not null) not valid"),
        ("validate constraint …", "alter table orders_m validate constraint total_ok"),
        ("rename column member_id to customer_id", "alter table orders_m rename column member_id to customer_id"),
        ("create index …", "create index orders_m_member on orders_m (member_id)"),
        ("create index concurrently …", "create index concurrently orders_m_member_c on orders_m (member_id)"),
    ]
    blocks = {"AccessExclusiveLock": (True, True), "ShareLock": (False, True), "ShareRowExclusiveLock": (False, True),
              "ShareUpdateExclusiveLock": (False, False)}
    for i, (label, sql) in enumerate(rows_):
        e = ddl[sql]
        y = 96 + i * 36
        heavy = e["rewrite"] or e["sec"] > 0.01
        rb, wb = blocks[e["lock"]]
        fill = C.CORAL_L if (heavy and wb) else (C.TEAL_L if not wb else C.WHITE)
        f.rect(34, y, 920, 30, fill=fill, stroke=C.GRAY)
        f.text(40, y + 20, label, size=11, anchor="start", mono=True)
        f.text(430, y + 20, e["lock"], size=11, anchor="start", mono=True)
        f.text(655, y + 20, "止まる" if rb else "通る", size=11, anchor="start", color=C.CORAL if rb else C.TEAL)
        f.text(735, y + 20, "止まる" if wb else "通る", size=11, anchor="start", color=C.CORAL if wb else C.TEAL)
        f.text(815, y + 20, "する" if e["rewrite"] else "—", size=11, anchor="start", color=C.CORAL if e["rewrite"] else C.INK)
        f.text(880, y + 20, f"{e['sec']:.3f} 秒", size=11, anchor="start")
    f.text(40, 505, "赤：書きこみを止めたまま、表を全部読む・書き直す（行が増えるほど長く止まる）　緑：書きこみを止めない　白：止めるが一瞬",
           size=11, anchor="start", color=C.GRAY_D)
    f.save(OUT / "migrate-locks.svg", "表を変える11の文について、取るロック、読む人と書く人が止まるか、表を書き直すか、かかった時間を並べた表。"
           "型の変更や乱数の既定値は書き直しになる")

    # 2. ロックの列
    q, qt = d["ddl"]["queue"], d["ddl"]["queue_timeout"]
    f = Fig(980, 420, "ロックの列：待っている ALTER の後ろに、ふつうの読みまで並ぶ")
    def lane(y, name, segs):
        f.text(30, y + 20, name, size=12, anchor="start", weight="bold")
        f.line(130, y + 18, 940, y + 18, color=C.GRAY, dash="4,4")
        for x1, x2, t, col in segs:
            f.rect(x1, y + 2, x2 - x1, 32, fill=col, stroke=C.GRAY_D)
            f.text((x1 + x2) / 2, y + 23, t, size=11)
    f.text(490, 72, "lock_timeout なし", size=12.5, weight="bold", color=C.CORAL)
    lane(84, "A 集計", [(140, 640, "select count(*) …（読んでいる途中：ACCESS SHARE）", C.TEAL_L)])
    lane(128, "B ALTER", [(170, 640, "ACCESS EXCLUSIVE を待つ", C.MUSTARD_L), (640, 700, "足す", C.CORAL_L)])
    lane(172, "C 注文画面", [(220, 640, f"1行を読むだけなのに待つ（{q['c_sec']} 秒）", C.CORAL_L), (640, 690, "読む", C.TEAL_L)])
    f.text(490, 248, "lock_timeout = '200ms'", size=12.5, weight="bold", color=C.TEAL)
    lane(260, "A 集計", [(140, 640, "select count(*) …", C.TEAL_L)])
    lane(304, "B ALTER", [(170, 240, "待つ", C.MUSTARD_L), (240, 600, f"{qt['b_sec']} 秒であきらめる（{qt['b_error']}）→ あとでやり直す", C.WHITE)])
    lane(348, "C 注文画面", [(240, 300, "読む", C.TEAL_L)])
    f.save(OUT / "migrate-queue.svg", "Aが読んでいる途中にBのALTERがロックを待つと、あとから来たCの読みもBの後ろで待たされる図。"
           "lock_timeoutを付けるとBが0.2秒であきらめ、Cはすぐ読める")

    # 3. 段階に分ける
    f = Fig(980, 410, "名前を変えるなら、6つの段階に分ける（足す・移す・確かめる・切りかえる・消す）")
    steps = [("① 足す", "customer_id を足す\n両方に書くトリガー", "v1"),
             ("② 移す", "少しずつ書き移す\n（1回は短く）", "v1"),
             ("③ 確かめる", "NOT VALID → VALIDATE\n索引は CONCURRENTLY", "v1"),
             ("④ 読みを切りかえ", "新しい列を読む版\nを配る", "v1→v2"),
             ("⑤ 書きを切りかえ", "古い列に書かない\n版を配る", "v2→v3"),
             ("⑥ 消す", "トリガーと古い列\nを消す", "v3")]
    for i, (h, body, ver) in enumerate(steps):
        x = 30 + i * 158
        f.rect(x, 90, 146, 150, fill=C.TEAL_L if i < 3 else (C.MUSTARD_L if i < 5 else C.CORAL_L), stroke=C.GRAY_D)
        f.text(x + 73, 116, h, size=12.5, weight="bold")
        for j, ln in enumerate(body.split("\n")):
            f.text(x + 73, 150 + j * 22, ln, size=11)
        f.text(x + 73, 222, f"アプリ：{ver}", size=11, color=C.GRAY_D)
        if i:
            f.arrow(x - 12, 165, x - 2, 165)
    f.text(490, 280, "どの時点でも、動いている全部の版のアプリが、そのときの表で正しく動く", size=12.5, weight="bold")
    f.note(80, 304, 820, 76,
           "①〜③はデータベースだけの変更。古い版（v1）のアプリは何も気づかない\n"
           "④⑤はアプリを1台ずつ入れかえる。入れかえの途中は、古い版と新しい版が同時に動く\n"
           "⑥のあとは戻せない。⑤までなら、いつでも1つ前に戻せる", size=11.5)
    f.save(OUT / "migrate-steps.svg", "列の名前を変える手順を6つの段階に分けた図。足す・移す・確かめる・読みの切りかえ・書きの切りかえ・消す。"
           "どの時点でも、動いている全部の版のアプリが正しく動く")

    # 4. 書き移しのあいだの待ち
    plt = mpl_setup()
    b = d["backfill"]
    fig, ax = plt.subplots(figsize=(10, 2.4))
    items = [("一度に全部（1つの update）", b["single"]), ("2万件ずつ", b["batched_20000"])]
    for i, (lab, v) in enumerate(items):
        col = C.CORAL if i == 0 else C.TEAL
        ax.barh(i, v["writer"]["max_sec"] * 1000, color=col)
        ax.text(v["writer"]["max_sec"] * 1000 * 1.15 + 1, i, f"{v['writer']['max_sec'] * 1000:,.0f} ms（全体 {v['sec']} 秒）",
                va="center", fontsize=9)
    ax.set_yticks(range(2), [x[0] for x in items], fontsize=9)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(1, 20000)
    ax.set_xlabel("同じ時間に注文を1行更新した人の、いちばん長い待ち（ミリ秒、目盛りは10倍ずつ）", fontsize=9)
    ax.set_title(f"{b['batched_20000']['rows']:,} 行を書き移すあいだ、お店の更新はどれだけ待たされたか", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "migrate-backfill.svg")


# ---------------------------------------------------------------- 007 PITRとレプリカ
def _lsn(t):
    a, b = t.split("/")
    return (int(a, 16) << 32) + int(b, 16)


def l007():
    d = json.loads((ANS / "A01-DB-007/experiment/pitr.json").read_text(encoding="utf-8"))
    a = d["accident"]

    # 1. 仕組み：ベースバックアップ＋WAL
    f = Fig(980, 380, "ある時点に戻す：全体のコピー（ベースバックアップ）に、保管した WAL を目標まで流す")
    f.rect(40, 90, 170, 70, fill=C.TEAL_L, stroke=C.GRAY_D)
    f.text(125, 120, "主（primary）", size=13, weight="bold")
    f.text(125, 143, "変更を WAL に書く", size=11)
    xs = [270 + i * 84 for i in range(7)]
    for i, x in enumerate(xs):
        f.rect(x, 100, 74, 50, fill=C.MUSTARD_L, stroke=C.GRAY_D)
        f.text(x + 37, 130, f"WAL {i + 1}", size=11, mono=True)
    f.arrow(212, 125, 266, 125)
    f.text(560, 82, "WAL を1本ずつ保管する（archive_command）", size=11.5, color=C.GRAY_D)
    f.rect(40, 210, 170, 60, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(125, 236, "ベースバックアップ", size=12, weight="bold")
    f.text(125, 256, f"（{a['base_backup_mb']} MB・{a['rows_at_backup']} 件の時点）", size=10.5)
    f.arrow(125, 162, 125, 206, color=C.GRAY_D)
    f.text(140, 190, "pg_basebackup", size=10.5, anchor="start", mono=True)
    f.rect(270, 210, 4 * 84 - 10, 60, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(270 + (4 * 84 - 10) / 2, 245, "目標まで流す（ここで止める）", size=12)
    f.line(270 + 4 * 84 - 5, 92, 270 + 4 * 84 - 5, 290, color=C.CORAL, sw=2.4)
    f.text(270 + 4 * 84, 306, "目標：事故のトランザクションの直前", size=11.5, color=C.CORAL, anchor="middle")
    f.rect(270 + 4 * 84 + 10, 210, 3 * 84 - 20, 60, fill=C.WHITE, stroke=C.GRAY, dash="5,4")
    f.text(270 + 4 * 84 + 10 + (3 * 84 - 20) / 2, 245, "流さない", size=12, color=C.GRAY_D)
    f.note(40, 322, 900, 44, "別のコンテナにコピーを戻し、recovery.signal と restore_command・目標を書いて起動する。"
           "主はそのまま動かしておける", size=11.5)
    f.save(OUT / "pitr-wal.svg", "主がWALを1本ずつ保管し、ベースバックアップのコピーに、保管したWALを目標の時点まで流して止める仕組みの図")

    # 2. 事故の時間の流れと、3つの目標
    r = a["restore"]
    f = Fig(980, 400, "事故の前後と、どこまで戻すか（実験室で起こした事故）")
    f.line(60, 130, 930, 130, color=C.INK, sw=2)
    marks = [(80, "ベースバックアップ", f"{a['rows_at_backup']} 件", C.GRAY_D),
             (330, "店長が覚えていた時刻", f"{a['rows_before_accident']} 件", C.MUSTARD),
             (520, "事故：delete from orders", f"直前 {a['rows_just_before_accident']} 件", C.CORAL),
             (840, "気づいた", f"{a['rows_after_accident']} 件（新しい注文）", C.GRAY_D)]
    for x, t1, t2, col in marks:
        f.line(x, 112, x, 148, color=col, sw=2.4)
        f.text(x, 98, t1, size=11.5, color=col, weight="bold")
        f.text(x, 168, t2, size=11)
    f.text(205, 122, "注文が入り続ける", size=10.5, color=C.GRAY_D)
    f.text(425, 122, "さらに100件", size=10.5, color=C.GRAY_D)
    f.text(680, 122, "事故のあとも注文", size=10.5, color=C.GRAY_D)
    rows = [("時刻で戻す", r["time"]["rows"], 330, "覚えていた時刻のあとの100件を失う", C.MUSTARD_L),
            ("トランザクション番号で戻す（直前まで）", r["xid"]["rows"], 520, "消す直前まで全部ある", C.TEAL_L),
            ("最後まで流す", r["end"]["rows"], 840, "事故まで再現してしまう", C.CORAL_L)]
    for i, (lab, n, x, note, col) in enumerate(rows):
        y = 200 + i * 48
        f.rect(80, y, x - 80, 34, fill=col, stroke=C.GRAY_D)
        f.text(90, y + 22, f"{lab}：{n} 件", size=11.5, anchor="start")
        if x > 800:
            f.text(x - 10, y + 22, note, size=11, anchor="end", color=C.GRAY_D)
        else:
            f.text(x + 12, y + 22, note, size=11, anchor="start", color=C.GRAY_D)
    f.text(490, 375, f"番号で戻したコンテナから、消えた注文だけを主に戻す → {a['rows_after_merge']} 件（事故のあとの注文も残る）",
           size=12, weight="bold", color=C.TEAL)
    f.save(OUT / "pitr-timeline.svg", "ベースバックアップから事故、気づくまでの時間の流れの図。"
           "時刻・トランザクション番号・最後まで、の3つの目標で戻した結果の件数を並べた")

    # 3. レプリカの遅れ
    plt = mpl_setup()
    smp = json.loads((ROOT / "1-workspace/07-db/07-pitr/fixtures/lag_samples.json").read_text())
    t0 = smp[0]["t"]
    ts = [x["t"] - t0 for x in smp]
    mb = [(_lsn(x["current"]) - _lsn(x["replay"])) / 1e6 if x["replay"] else 0 for x in smp]
    rl = [x["replay_lag"] or 0 for x in smp]
    st = d["lag"]["stalls"][0]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.axvspan(st["start"] - t0, st["end"] - t0, color=C.MUSTARD_L, alpha=0.7, lw=0)
    ax.text((st["start"] + st["end"]) / 2 - t0, max(mb) * 1.08, f"反映が止まった {st['sec']} 秒（レプリカを一時停止）", ha="center", fontsize=9)
    ax.plot(ts, mb, color=C.CORAL, label="主との差（MB）＝ 現在の位置 − 反映した位置")
    ax.set_ylabel("差（MB）", fontsize=9)
    ax.set_ylim(0, max(mb) * 1.2)
    ax2 = ax.twinx()
    ax2.plot(ts, rl, color=C.TEAL, label="replay_lag（秒）", ls="--")
    ax2.set_ylabel("replay_lag（秒）", fontsize=9)
    ax2.set_ylim(0, max(rl) * 1.2 + 0.5)
    ax.set_xlabel("時間（秒）", fontsize=9)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8.5, loc="upper left", frameon=False)
    ax.set_title("重い書きこみと、レプリカを止めたとき：止まっているあいだ、replay_lag は古い値のまま", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "replica-lag.svg")


# ---------------------------------------------------------------- 008 正規形と、わざと崩す判断
def l008():
    d = json.loads((ANS / "A01-DB-008/experiment/denorm.json").read_text(encoding="utf-8"))

    # 1. 一覧表を分ける
    f = Fig(980, 430, "1枚の一覧表を、関数従属にそって分ける")
    cols = ["order_id", "line", "ordered_at", "store_id", "store_name", "region",
            "product_id", "product_name", "category", "unit_price", "qty"]
    x0, w = 30, 84
    for i, c in enumerate(cols):
        fill = C.CORAL_L if c in ("store_name", "region") else C.MUSTARD_L if c in ("ordered_at", "store_id") else \
            C.TEAL_L if c in ("product_name", "category") else C.WHITE
        f.rect(x0 + i * w, 70, w - 4, 34, fill=fill, stroke=C.GRAY_D)
        f.text(x0 + i * w + (w - 4) / 2, 92, c, size=9.5, mono=True)
    f.text(x0, 60, "注文の一覧表（1行 = 1明細。キーは order_id と line）", size=11.5, anchor="start", weight="bold")
    f.note(30, 116, 440, 52, "部分従属：order_id → ordered_at, store_id\n（キーの一部だけで決まる）", size=11)
    f.note(490, 116, 460, 52, "推移従属：store_id → store_name, region、product_id → 名前・分類\n（キーでない列で決まる）", size=11)
    tabs = [("orders", ["order_id", "ordered_at", "store_id"], C.MUSTARD_L),
            ("stores", ["store_id", "store_name", "region"], C.CORAL_L),
            ("products", ["product_id", "product_name", "category"], C.TEAL_L),
            ("order_lines", ["order_id", "line", "product_id", "unit_price", "qty"], C.WHITE)]
    for j, (name, cs, col) in enumerate(tabs):
        x = 30 + j * 238
        f.arrow(x + 110, 172, x + 110, 210, color=C.GRAY_D)
        f.rect(x, 214, 224, 28 + 24 * len(cs), fill=col, stroke=C.GRAY_D)
        f.text(x + 112, 234, name, size=12, weight="bold", mono=True)
        for k, c in enumerate(cs):
            f.text(x + 16, 258 + k * 24, c, size=10.5, anchor="start", mono=True)
    f.text(30 + 3 * 238 + 112, 390, "unit_price は残す：注文したときの値段", size=11, color=C.TEAL, weight="bold")
    f.text(30 + 3 * 238 + 112, 408, "（7月の値上げで、品物の値段とはちがう）", size=10.5, color=C.GRAY_D)
    f.text(250, 390, "店3 の地域が1行だけ「東海」：同じ事実を何度も書くと、ずれる", size=11, color=C.CORAL)
    f.save(OUT / "normal-split.svg", "注文の一覧表の列を、部分従属と推移従属にそって、注文・店・品物・明細の4つの表に分ける図")

    # 2. 3つの持ち方の、読む速さ・書く重さ・大きさ
    plt = mpl_setup()
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.0))
    labels = ["毎回つなぐ", "写した表", "集計表"]
    cols_ = [C.GRAY, C.MUSTARD, C.TEAL]
    v = [round(d["norm_ms"]), round(d["flat_ms"]), d["summary_ms"]]
    ax = axes[0]
    ax.bar(labels, v, color=cols_)
    ax.set_yscale("log")
    for i, x in enumerate(v):
        ax.text(i, x * 1.3, f"{x:g}", ha="center", fontsize=9)
    ax.set_title("2026年の月×地域×分類（ミリ秒・対数）", fontsize=9.5, loc="left")
    ax.set_ylim(0.01, 5000)
    ax = axes[1]
    ins = d["insert_10k_sec"]
    ax.bar(["そのまま", "集計表も直す"], [ins["plain"], ins["with_summary_trigger"]], color=[C.GRAY, C.CORAL])
    for i, x in enumerate([ins["plain"], ins["with_summary_trigger"]]):
        ax.text(i, x + 0.01, f"{x} 秒", ha="center", fontsize=9)
    ax.set_title("明細1万行を入れる（秒）", fontsize=9.5, loc="left")
    ax.set_ylim(0, ins["with_summary_trigger"] * 1.3)
    ax = axes[2]
    sz = d["size_mb"]
    ax.bar(["明細＋注文", "写した表"], [sz["order_items"] + sz["orders"], sz["sales_flat"]], color=[C.GRAY, C.MUSTARD])
    for i, x in enumerate([sz["order_items"] + sz["orders"], sz["sales_flat"]]):
        ax.text(i, x + 5, f"{x:.0f} MB", ha="center", fontsize=9)
    ax.set_title("大きさ：写した表は元の表に足して持つ（MB）", fontsize=9.5, loc="left")
    ax.set_ylim(0, 340)
    for a in axes:
        a.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "denorm-cost.svg")

    # 3. 崩したあとに起きること
    f = Fig(980, 350, "崩すと、何を払うか（実験室で測った結果）")
    hdr = ["持ち方", "読む", "書いたあと", "分類を変えたら"]
    xs = [30, 230, 420, 690]
    ws = [200, 190, 270, 260]
    rc = d["recategorize"]
    hr = d["hot_row"]
    rows = [("写した表（sales_flat）", f"{round(d['flat_ms'])} ms", "写しも直さないと、ずれる", f"{rc['flat_stale_rows']:,} 行が古いまま\n直すのに {rc['fix_flat_sec']} 秒"),
            ("マテリアライズドビュー", f"{d['mv_ms']:g} ms", f"作り直すまで古い\n（作り直しは {d['mv_refresh_sec']} 秒）", "作り直せば正しい"),
            ("トリガーで足す集計表", f"{d['summary_ms']:g} ms", f"同じ行に書く2人目は待つ\n（{hr['b_sec']} 秒待った）", f"{rc['summary_stale_groups']} グループがずれる\n（足し引きの規則がない）")]
    for i, h in enumerate(hdr):
        f.rect(xs[i], 56, ws[i], 34, fill=C.GRAY_D, stroke=C.GRAY_D)
        f.text(xs[i] + ws[i] / 2, 78, h, size=12, weight="bold", color=C.WHITE)
    for r, row in enumerate(rows):
        y = 96 + r * 72
        for i, cell in enumerate(row):
            f.rect(xs[i], y, ws[i], 66, fill=C.WHITE if i else C.TEAL_L, stroke=C.GRAY)
            for k, part in enumerate(cell.split("\n")):
                f.text(xs[i] + ws[i] / 2, y + 30 + k * 20 - (10 if "\n" in cell else 0), part, size=11)
    f.text(490, 332, f"毎回つなぐなら {round(d['norm_ms'])} ms。ずれは起きない", size=11.5, color=C.GRAY_D)
    f.save(OUT / "denorm-pay.svg", "写した表・マテリアライズドビュー・トリガーで足す集計表の3つについて、読む速さと、書いたあと・分類を変えたあとに起きることを並べた表")


# ---------------------------------------------------------------- 009 ストレージエンジンを作る
def l009():
    d = json.loads((ANS / "A01-DB-009/experiment/storage.json").read_text(encoding="utf-8"))

    # 1. LSM の全体
    f = Fig(980, 420, "LSM 木のキー・バリュー・ストア：書くのは追記だけ")
    f.rect(30, 70, 150, 60, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(105, 98, "put / delete", size=12.5, weight="bold", mono=True)
    f.text(105, 118, "書く・消す", size=10.5)
    f.arrow(182, 90, 250, 90)
    f.text(216, 80, "① 先に", size=10.5, color=C.CORAL)
    f.rect(254, 64, 260, 52, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(384, 87, "WAL（wal.log）", size=12.5, weight="bold")
    f.text(384, 106, "追記して fsync。CRC で壊れを見つける", size=10.5)
    f.arrow(182, 116, 250, 160)
    f.text(212, 152, "② 次に", size=10.5, color=C.TEAL)
    f.rect(254, 140, 260, 52, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(384, 163, "メモリの表（memtable）", size=12.5, weight="bold")
    f.text(384, 182, "いっぱいになったら書き出す", size=10.5)
    f.arrow(384, 194, 384, 232)
    f.text(398, 210, "③ flush：キーの順に並べて書く", size=10.5, anchor="start")
    f.text(398, 228, "→ MANIFEST に足す → WAL を空に", size=10.5, anchor="start")
    for i in range(5):
        x = 60 + i * 120
        f.rect(x, 240, 104, 56, fill=C.MUSTARD_L, stroke=C.GRAY_D)
        f.text(x + 52, 264, f"SSTable {i + 1}", size=11, weight="bold")
        f.text(x + 52, 284, "キー順・不変", size=10)
    f.text(360, 316, "← 古い　　　　　　　　　　　新しい →", size=10.5, color=C.GRAY_D)
    f.arrow(320, 330, 320, 356, color=C.GRAY_D)
    f.text(334, 348, "④ compact：まとめて1つに（古い値と消した印を捨てる）", size=10.5, anchor="start")
    f.rect(240, 362, 160, 40, fill=C.MUSTARD_L, stroke=C.GRAY_D)
    f.text(320, 387, "SSTable", size=11, weight="bold")
    f.rect(680, 64, 270, 270, fill=C.WHITE, stroke=C.GRAY)
    f.text(815, 90, "get（探す順）", size=12.5, weight="bold")
    steps = [(0, "1. メモリの表"), (0, "2. 新しい SSTable から古いほうへ"), (18, "ブルームフィルタが「ない」なら"),
             (18, "ファイルを読まずに飛ばす"), (0, "3. 見つかった最初の値で止まる"), (18, "消した印なら「ない」")]
    for i, (dx, t) in enumerate(steps):
        f.text(700 + dx, 122 + i * 30, t, size=11, anchor="start")
    f.save(OUT / "lsm-flow.svg", "書きこみはWALに追記してからメモリの表に入れ、いっぱいになるとキーの順のSSTableに書き出し、ときどき1つにまとめる。"
           "探すときはメモリの表、新しいSSTableの順に見る")

    # 2. fsync の仕方と速さ
    plt = mpl_setup()
    fs = d["fsync"]
    labels = ["fsync なし", "100件ごと\nfsync", "1件ごと\nfsync", "1件ごと\nF_FULLFSYNC"]
    vals = [fs["never"]["writes_per_sec"], fs["batch100"]["writes_per_sec"], fs["always"]["writes_per_sec"],
            fs["fullfsync"]["writes_per_sec"]]
    fig, ax = plt.subplots(figsize=(9.5, 3.2))
    bars = ax.barh(labels[::-1], vals[::-1], color=[C.TEAL, C.MUSTARD, C.GRAY, C.CORAL][::-1])
    ax.set_xscale("log")
    for b, v in zip(bars, vals[::-1]):
        ax.text(v * 1.15, b.get_y() + b.get_height() / 2, f"{v:,} 件/秒", va="center", fontsize=9)
    ax.set_xlim(100, 10_000_000)
    ax.set_title("WAL に1件ずつ書く速さ（この Mac・対数）。速いほど、落ちたときに消える分が増える", fontsize=10, loc="left")
    ax.tick_params(labelsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "storage-fsync.svg")

    # 3. 読む・書く・場所の増幅
    lm = d["lsm"]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.0))
    cats = ["まとめない", "10回ごとに\nまとめる"]
    a, b = lm["compact_none"], lm["compact_every_10"]
    axes[0].bar(cats, [a["puts_per_sec"], b["puts_per_sec"]], color=[C.TEAL, C.MUSTARD])
    axes[0].set_title("10万件を書く（件/秒）", fontsize=9.5, loc="left")
    axes[1].bar(cats, [a["write_amp"], b["write_amp"]], color=[C.TEAL, C.MUSTARD])
    axes[1].set_title("書いたバイト ÷ データ（書きこみの増幅）", fontsize=9.5, loc="left")
    miss = [lm["bloom_1bit_miss_reads_per_get"], a["miss_reads_per_get"], b["miss_reads_per_get"]]
    axes[2].bar(["1キー1ビット\n（50個）", "1キー10ビット\n（50個）", "まとめた\n（1個）"], miss, color=[C.CORAL, C.TEAL, C.MUSTARD])
    axes[2].set_title("ないキーで読む SSTable の数", fontsize=9.5, loc="left")
    for ax, vs in zip(axes, [[a["puts_per_sec"], b["puts_per_sec"]], [a["write_amp"], b["write_amp"]], miss]):
        for i, v in enumerate(vs):
            ax.text(i, v * 1.03, f"{v:,}", ha="center", fontsize=9)
        ax.set_ylim(0, max(vs) * 1.25)
        ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "storage-amp.svg")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
