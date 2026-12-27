"""17章の図を作る。 python 2-materials/tools/figs/ch17.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/17-cap/img"
ANS = ROOT / "2-materials/answers/advanced/cap"
DAY = ROOT / "1-workspace/17-cap/day"


def pct(values, p):
    s = sorted(values)
    return s[max(1, -(-p * len(s) // 100)) - 1]


# ---------------------------------------------------------------- 001 要件と設計
def l001():
    d = json.loads((ANS / "A01-CAP-001/experiment/estimate.json").read_text(encoding="utf-8"))
    n = d["nfr"]

    # 1. 見積もりの流れ
    f = Fig(1000, 300, "打ち合わせの数から、いちばん混む 1 秒と台数を出す")
    steps = [("会員", "80 万人"), ("当日開く", f"{n['opens']:,} 回\n（25%）"), ("API の呼び出し", f"{n['calls']:,} 回\n（1 回 8 回）"),
             ("10 時からの 10 分", f"1 秒 {n['window_rps']} 件\n（35% が 600 秒に）"), ("いちばん混む 1 秒", f"{n['peak_rps']:,} 件\n（× 1.5）"),
             ("サーバー", f"{n['servers']} 台\n（× 1.3 ÷ 300）")]
    for i, (h, v) in enumerate(steps):
        x = 30 + i * 160
        fill = C.CORAL_L if i == 4 else (C.TEAL_L if i == 5 else C.WHITE)
        f.box(x, 80, 140, 110, v, fill=fill, stroke=C.GRAY_D, size=12.5)
        f.text(x + 70, 70, h, size=11.5, weight="bold")
        if i:
            f.arrow(x - 20, 135, x - 2, 135, color=C.GRAY_D)
    f.note(30, 220, 940, 50, f"約束の数：p99 {n['p99_ms']} ミリ秒・可用性 {n['availability'] * 100:.1f}%（12 時間で止まってよいのは {n['error_budget_s']} 秒）・"
           f"売りすぎ 0（{n['stock']:,} 袋）・1 回 {n['max_per_order']} 袋まで", size=12)
    f.save(OUT / "design-estimate.svg", "会員80万人の25%が開き、1回8回呼ぶと160万回。35%が10分に集まり、いちばん混む1秒は1,400件。余裕を見てサーバーは7台")

    # 2. 前提が変わると
    plt = mpl_setup()
    spikes = [1.0, 1.5, 2.0, 3.0]
    shares = [0.15, 0.25, 0.35]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    cols = [C.TEAL, C.MUSTARD, C.CORAL]
    for sh, c in zip(shares, cols):
        ys = [d["grid"][f"{sh}-{sp}"]["servers"] for sp in spikes]
        ax.plot(spikes, ys, marker="o", color=c, lw=2.4, label=f"当日開く割合 {int(sh * 100)}%")
        for x, y in zip(spikes, ys):
            ax.text(x, y + 0.5, str(y), ha="center", fontsize=10, color=c)
    ax.plot([1.5], [7], "s", color=C.INK, ms=9)
    ax.text(1.55, 5.6, "いまの見積もり（7 台）", fontsize=10)
    ax.set_xticks(spikes)
    ax.set_xlabel("いちばん混む 1 秒の倍率（10 分の平均に対して）")
    ax.set_ylabel("サーバーの台数")
    ax.set_ylim(0, 20)
    ax.set_title("前提が少し変わるだけで、要る台数は 3 台から 17 台まで動く", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9.5, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "design-what-if.svg")

    # 3. 約束と API
    sys.path.insert(0, str(DAY / "tools"))
    import promises
    mine = promises.promises(json.loads((ANS / "day/spec/openapi.json").read_text(encoding="utf-8")))
    ai = promises.promises(json.loads((DAY / "review/ai_openapi.json").read_text(encoding="utf-8")))
    f = Fig(1000, 420, f"お客さまとの約束を、API の仕様に書き表す（AI の案 {sum(ai.values())}/9・直した仕様 {sum(mine.values())}/9）")
    f.text(640, 62, "AI の案", size=12, weight="bold")
    f.text(760, 62, "直した仕様", size=12, weight="bold")
    for i, k in enumerate(mine):
        y = 76 + i * 36
        f.text(40, y + 22, k, size=11.5, anchor="start")
        for x, ok in ((600, ai[k]), (720, mine[k])):
            f.box(x, y + 4, 80, 28, "○" if ok else "×", fill=C.TEAL_L if ok else C.CORAL_L,
                  stroke=C.TEAL if ok else C.CORAL, size=13)
    f.save(OUT / "design-promises.svg", "打ち合わせの約束9つのうち、AIが書いたAPIの案は2つしか書き表していなかった。直した仕様は9つすべてを書き表している")


# ---------------------------------------------------------------- 002 注文の基盤
def l002():
    d = json.loads((ANS / "A01-CAP-002/experiment/race.json").read_text(encoding="utf-8"))

    # 1. 読んでから書く と 条件付きで引く
    f = Fig(1000, 400, "在庫を読んでから書くと、間に割りこまれる。条件付きの UPDATE なら、DB が 1 つずつ確かめる")
    f.text(250, 70, "AI の最初の案：読む → 確かめる → 書く", size=13, weight="bold")
    rows = [("A：残りを読む", "1"), ("B：残りを読む", "1"), ("A：1 - 1 = 0 を書く", "0"), ("B：1 - 1 = 0 を書く", "0")]
    for i, (t, q) in enumerate(rows):
        y = 90 + i * 52
        col = C.TEAL_L if t.startswith("A") else C.MUSTARD_L
        f.box(40, y, 300, 40, t, fill=col, stroke=C.GRAY_D, size=12)
        f.text(370, y + 25, f"在庫 {q}", size=12, anchor="start")
    f.note(40, 305, 420, 60, "2 人とも買えた。在庫は 0 のまま。\n最後の 1 袋を 2 回売った（失われた更新）", size=12)
    f.text(750, 70, "直した案：条件付きで引く", size=13, weight="bold")
    f.box(540, 90, 420, 60, "UPDATE stock SET qty = qty - 1\nWHERE sku = ? AND qty >= 1", fill=C.WHITE, stroke=C.TEAL, size=12)
    f.box(540, 170, 200, 44, "A：1 行変わった → 注文", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.box(760, 170, 200, 44, "B：0 行 → 売り切れ（409）", fill=C.CORAL_L, stroke=C.CORAL, size=12)
    f.note(540, 240, 420, 125, "同じトランザクションで、注文・Idempotency-Key・\nイベント（outbox）も書く。\n全部書けるか、全部書かないか", size=12)
    f.save(OUT / "orders-race.svg", "読んでから書く案では、AとBが同じ残り1を読み、2人とも買えてしまう。条件付きのUPDATEなら、Bは0行になり売り切れを返す")

    # 2. 結果
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    labels = ["AI の最初の案", "自分の store"]
    sold = [d["naive"]["race"]["sold"], d["mine"]["race"]["sold"]]
    ax.bar(labels, sold, color=[C.CORAL, C.TEAL])
    ax.axhline(50, color=C.GRAY_D, ls="--", lw=1)
    ax.text(1.45, 54, "在庫 50", ha="right", color=C.GRAY_D, fontsize=10)
    for i, v in enumerate(sold):
        ax.text(i, v + 4, f"{v} 袋", ha="center", fontsize=11)
    ax.set_ylim(0, 230)
    ax.set_title("最後の 50 袋に 200 人：売れた数", loc="left", fontsize=10.5)
    orders = [d["naive"]["retry"]["orders"], d["mine"]["retry"]["orders"]]
    ax2.bar(labels, orders, color=[C.CORAL, C.TEAL])
    ax2.axhline(100, color=C.GRAY_D, ls="--", lw=1)
    ax2.text(1.45, 106, "100 人", ha="right", color=C.GRAY_D, fontsize=10)
    for i, v in enumerate(orders):
        ax2.text(i, v + 6, f"{v} 件", ha="center", fontsize=11)
    ax2.set_ylim(0, 350)
    ax2.set_title("100 人が 3 回ずつ送り直す：できた注文", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "orders-result.svg")

    # 3. outbox
    f = Fig(1000, 330, "outbox：イベントを、注文と同じトランザクションで DB に書き、あとで別の係が送る")
    f.box(40, 80, 400, 170, "", fill=C.WHITE, stroke=C.TEAL)
    f.text(240, 102, "1 つのトランザクション（BEGIN IMMEDIATE 〜 COMMIT）", size=12, weight="bold", color=C.TEAL)
    for i, t in enumerate(["stock を条件付きで引く", "orders に注文を書く", "idem にキーを書く", "outbox にイベントを書く"]):
        f.box(70 + (i % 2) * 180, 120 + (i // 2) * 60, 160, 44, t, fill=C.TEAL_L, stroke=C.TEAL, size=11.5)
    f.box(520, 120, 180, 60, "送る係\n（あとの章）", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12)
    f.box(780, 120, 180, 60, "ポイント・\nレジとの連携", fill=C.WHITE, stroke=C.GRAY_D, size=12)
    f.arrow(440, 150, 518, 150, color=C.GRAY_D, label="送っていないものを読む", label_size=10)
    f.arrow(700, 150, 778, 150, color=C.GRAY_D, label="送る・印を付ける", label_size=10)
    f.note(40, 270, 920, 40, "注文を書いたあとでイベントを送ると、間で落ちたときイベントが消える。outbox なら、落ちても DB に残っていて送り直せる", size=11.5)
    f.save(OUT / "orders-outbox.svg", "在庫を引く、注文を書く、キーを書く、イベントを書くを1つのトランザクションで行い、送る係があとでoutboxのイベントを送る")


# ---------------------------------------------------------------- 003 測って直す
def l003():
    d = json.loads((ANS / "A01-CAP-003/experiment/load.json").read_text(encoding="utf-8"))

    # 1. 返事を待つ測り方の見落とし
    plt = mpl_setup()
    om = d["omission"]
    names = list(om)
    fig, ax = plt.subplots(figsize=(10, 3.4))
    labels = ["返事を待つ（4 人）", "決めた時刻に出す（1 秒 400 件）"]
    keys = [("p50_ms", "p50"), ("p99_ms", "p99"), ("max_ms", "最大")]
    w = 0.25
    for j, (k, lab) in enumerate(keys):
        vals = [om[n][k] for n in names]
        xs = [i + (j - 1) * w for i in range(len(names))]
        ax.bar(xs, vals, w, label=lab, color=[C.TEAL_L, C.TEAL, C.GRAY_D][j])
        for x, v in zip(xs, vals):
            ax.text(x, v * 1.15, f"{v:.0f}", ha="center", fontsize=10)
    ax.set_yscale("log")
    ax.set_ylim(1, 5000)
    ax.set_xticks(range(len(names)), labels)
    ax.set_ylabel("ミリ秒（対数）")
    ax.legend(loc="upper left", fontsize=10, ncol=3)
    ax.set_title("同じ「1 秒止まるサーバー」を、2 つの測り方で", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "perf-omission.svg")

    # 2. 件数を上げたときの p99
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for label, col in (("AI の版", C.CORAL), ("自分の版", C.TEAL)):
        rows = d["sweep"][label]
        xs = [int(r) for r in rows]
        ys = [rows[r]["p99_ms"] for r in rows]
        ax.plot(xs, ys, marker="o", color=col, label=label + "（p99）")
    ax.axhline(300, color=C.GRAY_D, ls="--", lw=1)
    ax.text(605, 330, "目標 p99 300 ミリ秒", ha="right", color=C.GRAY_D, fontsize=10)
    ax.set_yscale("log")
    ax.set_ylim(10, 20000)
    ax.set_xlabel("1 秒あたりの頼み（2 割が決済つきの注文）")
    ax.set_ylabel("p99（ミリ秒・対数）")
    ax.legend(loc="upper left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "perf-sweep.svg")

    # 3. ロックを持つ時間
    f = Fig(1000, 360, "SQLite の書きこみは 1 つずつ。外を待つ間ロックを持つと、全員が並ぶ")
    def lane(y, title, segs, col):
        f.text(40, y + 22, title, size=12.5, weight="bold", anchor="start")
        for x0, x1, t, fill in segs:
            f.box(250 + x0, y, x1 - x0, 36, t, fill=fill, stroke=col, size=11)
    lane(80, "AI の版：注文 A", [(0, 40, "鍵", C.CORAL_L), (40, 340, "決済を待つ 15 ms（鍵を持ったまま）", C.CORAL_L), (340, 400, "書く", C.CORAL_L)], C.CORAL)
    lane(126, "AI の版：注文 B", [(0, 400, "鍵が空くのを待つ", C.WHITE), (400, 700, "決済を待つ 15 ms", C.CORAL_L)], C.CORAL)
    f.note(250, 172, 700, 30, "1 件 15 ms 以上鍵を持つので、注文は多くても 1 秒に約 66 件（1000 ÷ 15）。それを超えると待ち行列が伸び続ける", size=11)
    lane(230, "自分の版：注文 A", [(0, 300, "決済を待つ（鍵なし）", C.TEAL_L), (300, 360, "鍵・書く", C.TEAL_L)], C.TEAL)
    lane(276, "自分の版：注文 B", [(0, 300, "決済を待つ（鍵なし）", C.TEAL_L), (360, 420, "鍵・書く", C.TEAL_L)], C.TEAL)
    f.text(970, 320, "鍵を持つのは書く数ミリ秒だけ", size=11, anchor="end", color=C.TEAL)
    f.save(OUT / "perf-lock.svg", "AIの版は決済の15ミリ秒の間も鍵を持ち、Bは鍵が空くまで待つ。自分の版は鍵を持たずに決済を待ち、書くときだけ鍵を持つ")


# ---------------------------------------------------------------- 004 壊して確かめる
def l004():
    d = json.loads((ANS / "A01-CAP-004/experiment/chaos.json").read_text(encoding="utf-8"))

    # 1. 送り直しの嵐
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 5.4), sharex=True)
    for name, col in (("AI の案", C.CORAL), ("自分の案", C.TEAL)):
        r = d["down"][name]
        xs = list(range(len(r["calls_per_s"])))
        ax.plot(xs, [max(v, 0.8) for v in r["calls_per_s"]], marker="o", ms=3, color=col, label=name)
        ok = r["ok_share"]
        ax2.plot([i for i, v in enumerate(ok) if v is not None], [v * 100 for v in ok if v is not None],
                 marker="o", ms=3, color=col, label=name)
    for a in (ax, ax2):
        a.axvspan(3, 6, color=C.CORAL_L, alpha=0.6, lw=0)
    ax.axhline(200, color=C.GRAY_D, ls="--", lw=1)
    ax.text(19, 230, "決済がさばける量（1 秒 200 回）", ha="right", color=C.GRAY_D, fontsize=10)
    ax.text(4.5, 1.2, "決済が落ちている", ha="center", color=C.CORAL, fontsize=10)
    ax.set_yscale("log")
    ax.set_ylim(0.7, 5000)
    ax.set_ylabel("決済を呼んだ数／秒")
    ax.legend(loc="upper left", fontsize=10)
    ax2.set_ylim(-5, 105)
    ax2.set_ylabel("その秒に押した注文の\n成功の割合（%）")
    ax2.set_xlabel("時刻（秒）。注文は 1 秒 60 件・15 秒まで")
    fig.tight_layout()
    mpl_save(fig, OUT / "chaos-storm.svg")

    # 2. ブレーカーの状態
    f = Fig(1000, 330, "サーキットブレーカー：続けて失敗したら、しばらく呼ばずにすぐ失敗する")
    f.box(60, 130, 220, 80, "閉じている\n（ふつうに呼ぶ）", fill=C.TEAL_L, stroke=C.TEAL, size=13)
    f.box(390, 130, 220, 80, "開いている\n（呼ばずにすぐ失敗）", fill=C.CORAL_L, stroke=C.CORAL, size=13)
    f.box(720, 130, 220, 80, "半開き\n（1 件だけ試す）", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13)
    f.arrow(280, 150, 388, 150, color=C.GRAY_D)
    f.text(334, 138, "続けて N 回失敗", size=11)
    f.arrow(610, 150, 718, 150, color=C.GRAY_D)
    f.text(664, 138, "cooldown 秒たつ", size=11)
    f.arrow(720, 200, 612, 200, color=C.CORAL)
    f.text(666, 222, "試しが失敗", size=11, color=C.CORAL)
    f.path("M 830 210 C 830 290, 170 290, 170 214", stroke=C.TEAL, sw=2, marker=C.TEAL)
    f.text(500, 300, "試しが成功 → 閉じる（失敗の数を 0 に）", size=11.5, color=C.TEAL)
    f.text(170, 112, "成功すると、続けての失敗の数は 0 に戻る", size=11)
    f.save(OUT / "chaos-breaker.svg", "閉じている状態で続けてN回失敗すると開き、cooldown秒たつと半開きで1件だけ試す。成功なら閉じ、失敗ならまた開く")

    # 3. outbox を送る係が落ちたとき
    fig, ax = plt.subplots(figsize=(10, 3.2))
    rel = d["relay"]
    names = list(rel)
    diffs = [rel[n]["points"] - rel[n]["expected"] for n in names]
    cols = [C.CORAL, C.MUSTARD, C.TEAL]
    ax.barh(range(len(names)), diffs, color=cols)
    ax.axvline(0, color=C.GRAY_D, lw=1)
    for i, v in enumerate(diffs):
        lab = f"{v:+d} ポイント" + ("（届かなかった）" if v < 0 else "（2 回数えた）" if v > 0 else "（ぴったり）")
        ax.text(max(v, 0) + 8, i, lab, va="center", ha="left", fontsize=10.5)
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.set_xlim(-420, 420)
    ax.set_xlabel(f"付いたポイント − 付くはずのポイント（{rel[names[0]]['expected']}）")
    fig.tight_layout()
    mpl_save(fig, OUT / "chaos-relay.svg")


# ---------------------------------------------------------------- 005 守る
def l005():
    d = json.loads((ANS / "A01-CAP-005/experiment/attacks.json").read_text(encoding="utf-8"))

    # 1. データの流れと STRIDE
    f = Fig(1000, 420, "データの流れに、STRIDE の 6 つの脅威を当てはめる")
    f.box(40, 170, 150, 70, "アプリ\n（利用者）", fill=C.WHITE, stroke=C.GRAY_D, size=13)
    f.line(250, 70, 250, 380, color=C.CORAL, sw=2, dash="6 5")
    f.text(250, 60, "信頼の境界", size=11.5, color=C.CORAL)
    f.box(310, 150, 200, 110, "会員・ポイントの API\n（members_api.py）", fill=C.TEAL_L, stroke=C.TEAL, size=13)
    f.box(620, 80, 170, 56, "注文の DB", fill=C.WHITE, stroke=C.TEAL, size=12.5)
    f.box(620, 176, 170, 56, "会員の DB\n（ポイント・記録）", fill=C.WHITE, stroke=C.TEAL, size=12)
    f.box(620, 272, 170, 56, "レシートのフォルダ", fill=C.WHITE, stroke=C.TEAL, size=12.5)
    f.arrow(190, 205, 308, 205, color=C.GRAY_D)
    for y in (108, 204, 300):
        f.arrow(510, 205, 618, y, color=C.GRAY_D)
    tags = [(115, 270, "S：他人のトークンを使う"), (290, 300, "T：points を書きかえる・マイナスで使う"),
            (290, 322, "R：使っていないと言い張る"), (290, 344, "I：他人の情報・SQL・../・エラーの全文"),
            (290, 366, "D：連打（17-02 のレート制限）"), (290, 388, "E：role を admin にする")]
    for x, y, t in tags:
        f.text(x, y, t, size=11.5, anchor="middle" if x < 200 else "start", color=C.INK)
    f.note(820, 150, 160, 120, "外から来るもの\n（パス・本文・\nファイル名）は\nすべて疑う", size=11.5)
    f.save(OUT / "guard-stride.svg", "アプリと会員APIの間に信頼の境界があり、APIは注文DB・会員DB・レシートにつながる。S・T・R・I・D・Eの例をそれぞれ当てはめた")

    # 2. 攻めの結果
    names = list(d)
    attacks = list(d[names[0]])
    label = {"idor": "他人の会員情報（I）", "mass_assign": "項目を混ぜて書きかえ（T・E）", "negative_redeem": "マイナスで使う（T）",
             "sqli": "SQL インジェクション（I）", "traversal": "../ でファイルを読む（I）", "leak": "エラーの全文（I）"}
    f = Fig(1000, 70 + 46 * len(attacks) + 40, "自分の attacks.py で攻めた結果（127.0.0.1）")
    for j, n in enumerate(names):
        f.text(560 + j * 220, 80, n, size=13, weight="bold")
    for i, a in enumerate(attacks):
        y = 96 + i * 46
        f.text(60, y + 27, label[a], size=12.5, anchor="start")
        for j, n in enumerate(names):
            hit = d[n][a]
            f.box(470 + j * 220, y + 4, 180, 36, "× 通った" if hit else "○ 防いだ",
                  fill=C.CORAL_L if hit else C.TEAL_L, stroke=C.CORAL if hit else C.TEAL, size=12.5)
    f.save(OUT / "guard-matrix.svg", "6つの攻め方は、AIの最初の案ではすべて通り、自分の案ではすべて防いだ")

    # 3. 危ない書き方と直した書き方
    rows = [("持ち主", "who = パスの名前 → そのまま返す", "自分でなければ 404"),
            ("項目", "for k, v in body: SET {k} = ?", "nickname だけ受け付ける"),
            ("値", "points = points - n（n は何でも）", "1 以上の整数・足りなければ 409"),
            ("SQL", "f\"... sku = '{sku}'\"", "... sku = ?（値は別に渡す）"),
            ("ファイル", "receipts / name を読む", "名前の形・持ち主・フォルダの中か"),
            ("エラー", "traceback をそのまま返す", "{code, message} だけ返す")]
    f = Fig(1000, 80 + 44 * len(rows) + 30, "危ない書き方と、直した書き方")
    f.text(330, 72, "AI の最初の案", size=12.5, weight="bold", color=C.CORAL)
    f.text(760, 72, "直した案", size=12.5, weight="bold", color=C.TEAL)
    for i, (k, bad, good) in enumerate(rows):
        y = 86 + i * 44
        f.text(60, y + 24, k, size=12.5, weight="bold", anchor="start")
        f.box(150, y, 380, 34, bad, fill=C.CORAL_L, stroke=C.CORAL, size=11.5)
        f.box(570, y, 380, 34, good, fill=C.TEAL_L, stroke=C.TEAL, size=11.5)
    f.save(OUT / "guard-fix.svg", "持ち主・項目・値・SQL・ファイル・エラーの6つで、AIの案の危ない書き方と、直した書き方を並べた")


if __name__ == "__main__":
    names = sys.argv[1:] or [k[1:] for k in dir() if k.startswith("l0")]
    for n in names:
        globals()[f"l{n}"]()
        print(f"l{n} を作りました")
