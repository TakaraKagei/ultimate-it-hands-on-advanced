"""01章の図を作る。 python 2-materials/tools/figs/ch01.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/01-comp/img"
ANS = ROOT / "2-materials/answers/advanced/comp"
WS = ROOT / "1-workspace/01-comp"


# ---------------------------------------------------------------- 001 CPU
def l001():
    info = json.loads((ANS / "A01-COMP-001/experiment/cpu.json").read_text(encoding="utf-8"))

    # 1. パイプライン（figlib）
    stages = [("取り出す", C.TEAL_L), ("読み解く", C.MUSTARD_L), ("計算する", C.CORAL_L), ("書き戻す", C.GRAY)]
    f = Fig(940, 590, "CPUは、命令を流れ作業で進める（パイプライン）")
    x0, cw, rh = 170, 64, 34
    def grid(y, rows, title):
        f.text(24, y - 14, title, size=14, anchor="start", weight="bold")
        for c in range(10):
            f.text(x0 + c * cw + cw / 2, y + 4, f"{c + 1}", size=11, color=C.GRAY_D)
        f.text(x0 + 10 * cw + 12, y + 4, "時間（拍）→", size=11, color=C.GRAY_D, anchor="start")
        for r, row in enumerate(rows):
            name, start, col_over = row[:3]
            nst = row[3] if len(row) > 3 else 4
            yy = y + 14 + r * rh
            f.text(x0 - 12, yy + rh / 2 + 5, name, size=12.5, anchor="end")
            for s in range(nst):
                c = start + s
                fill = col_over or stages[s][1]
                f.rect(x0 + c * cw + 2, yy + 3, cw - 4, rh - 6, fill=fill, stroke=C.GRAY_D, rx=5, sw=1)
                if col_over != C.WHITE:
                    f.text(x0 + c * cw + cw / 2, yy + rh / 2 + 4.5, stages[s][0], size=10.5)
    grid(76, [(f"命令{i + 1}", i, None) for i in range(5)], "ふだん：4つの段を重ねて、1拍に1つずつ命令が終わる")
    f.note(x0 + 9 * cw - 40, 106, 190, 58, "命令1が終わる前に\n命令2〜4を始めている")
    y2 = 330
    rows = [("分岐の命令", 0, None), ("予想した先①", 1, None, 2), ("予想した先②", 2, None, 1), ("正しい先①", 3, None), ("正しい先②", 4, None)]
    grid(y2, rows, "予想が外れると：途中まで進めた命令を捨てて、やり直す")
    for r, k in ((1, 2), (2, 1)):
        yy = y2 + 14 + r * rh
        f.line(x0 + r * cw + 4, yy + rh / 2, x0 + (r + k) * cw - 4, yy + rh / 2, color=C.CORAL, sw=2.6)
    f.text(x0 + 3 * cw + 10, y2 + 14 + 1.5 * rh + 5, "← 3拍目の計算で外れと分かり、捨てる", size=12, color=C.CORAL, anchor="start", weight="bold")
    f.rect(x0 + 2 * cw + 2, y2 + 14 + 2, cw - 4, rh - 4, fill="none", stroke=C.CORAL, rx=5, sw=2.2)
    f.note(24, 540, 890, 36, "本物のCPUは段がもっと多く、同時に何本も流れる。外れたときに捨てる量も、そのぶん多い（この図は4段に省略）")
    f.save(OUT / "cpu-pipeline.svg", "4段のパイプライン。上は命令が1拍ずつずれて重なる様子。下は分岐の予想が外れ、途中まで進めた2つの命令を捨ててやり直す様子")

    plt = mpl_setup()

    # 2. 並べた数・ばらばらの数
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.0), gridspec_kw={"width_ratios": [1.2, 1.2, 0.8]})
    opts = ["-O0", "-O1", "-O2"]
    for ax, kind, title in ((axes[0], "branchy", "必ず分岐する書き方（C）"), (axes[1], "plain", "ふつうの書き方（C）")):
        xs = np.arange(3)
        s = [info["branch"][o]["sorted"][kind] for o in opts]
        r = [info["branch"][o]["random"][kind] for o in opts]
        b1 = ax.bar(xs - 0.2, s, 0.38, color=C.TEAL, label="並べた数")
        b2 = ax.bar(xs + 0.2, r, 0.38, color=C.CORAL, label="ばらばらの数")
        for b, v in list(zip(b1, s)) + list(zip(b2, r)):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.04, f"{v:.2f}", ha="center", fontsize=9)
        ax.set_xticks(xs); ax.set_xticklabels([f"cc {o}" for o in opts])
        ax.set_ylim(0, 3.0); ax.set_ylabel("1個あたりの時間（ナノ秒）")
        ax.set_title(title, loc="left", fontsize=10.5)
        ax.legend(fontsize=9, loc="upper left", ncol=2)
    ax = axes[2]
    p = info["python"]
    bs = ax.bar([0, 1], [p["sorted"], p["random"]], color=[C.TEAL, C.CORAL])
    for b, v in zip(bs, [p["sorted"], p["random"]]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.2, f"{v:.1f}", ha="center", fontsize=9)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["並べた数", "ばらばらの数"])
    ax.set_ylim(0, 13); ax.set_title("Pythonの for 文", loc="left", fontsize=10.5)
    ax.set_ylabel("1個あたりの時間（ナノ秒）")
    fig.suptitle("10万個の0〜255の数から「128以上だけ足す」。同じ計算でも、数の並びとコンパイルのしかたで速さが変わる（縦軸の目盛りに注意）", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    mpl_save(fig, OUT / "cpu-branch.svg")

    # 3. 型の長さ
    pr = info["period"]
    P = pr["P"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    ax = axes[0]
    ax.plot(P, pr["branchy"], "o-", color=C.CORAL, lw=1.8, ms=4, label="必ず分岐する書き方")
    ax.plot(P, pr["plain"], "s-", color=C.TEAL, lw=1.8, ms=4, label="ふつうの書き方（分岐なし）")
    ax.axhline(info["branch"]["-O1"]["random"]["branchy"], color=C.GRAY_D, ls=":", lw=1.2)
    ax.text(P[0], info["branch"]["-O1"]["random"]["branchy"] + 0.05, "ばらばらの数", fontsize=9, color=C.GRAY_D)
    ax.set_xscale("log", base=2); ax.set_xlabel("「足す・足さない」の型の長さ（くり返しの単位）")
    ax.set_ylabel("1個あたりの時間（ナノ秒）"); ax.set_ylim(0, 2.5)
    ax.set_title("実測（cc -O1）：型が長くなると、覚えきれずに遅くなる", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left", bbox_to_anchor=(0, 0.9))
    ax = axes[1]
    cols = {"4": C.GRAY_D, "8": C.MUSTARD, "12": C.CORAL, "16": C.TEAL, "20": C.INK}
    for k, v in info["sim"].items():
        ax.plot(P, v, "o-", color=cols[k], lw=1.6, ms=3.5, label=f"直前の {k} 回を覚える")
    ax.set_xscale("log", base=2); ax.set_xlabel("「足す・足さない」の型の長さ")
    ax.set_ylabel("予想が外れる割合"); ax.set_ylim(-0.02, 0.6)
    ax.set_title("作ったしくみ（H2）：覚える長さで、当てられる型の長さが決まる", loc="left", fontsize=10.5)
    ax.legend(fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.tight_layout()
    mpl_save(fig, OUT / "cpu-period.svg")

    # 4. 足し算の待ち（figlib）
    f = Fig(940, 400, "足す先が1つだと、前の答えを待つ。足す先を分けると、待たずに重ねられる")
    def chain(y, lanes, n, label, color):
        f.text(24, y - 10, label, size=14, anchor="start", weight="bold")
        L = 3
        x00, cwid = 120, 26
        for i in range(n):
            lane = i % lanes
            start = (i // lanes) * L + (lane if lanes == 1 else 0) * 0
            start = (i // lanes) * L if lanes > 1 else i * L
            yy = y + lane * 30
            f.rect(x00 + start * cwid, yy, L * cwid - 4, 24, fill=color, stroke=C.GRAY_D, rx=5, sw=1)
            f.text(x00 + start * cwid + (L * cwid - 4) / 2, yy + 16.5, f"+x{i}", size=11, mono=True)
        for lane in range(lanes):
            f.text(x00 - 10, y + lane * 30 + 16.5, "abcd"[lane] if lanes > 1 else "a", size=12, mono=True, anchor="end")
        return x00
    chain(84, 1, 8, "足す先1つ：a += x[i]（1つ足すたびに、答えが出るまで待つ）", C.CORAL_L)
    f.text(120 + 24 * 26 + 30, 84 + 16, "8回 × 待ち3拍 ＝ 24拍", size=12.5, anchor="start", color=C.CORAL, weight="bold")
    chain(190, 4, 8, "足す先4つ：a・b・c・d に順に足す（4つの足し算が、同時に進む）", C.TEAL_L)
    f.text(120 + 6 * 26 + 30, 190 + 50, "2回 × 待ち3拍 ＝ 6拍", size=12.5, anchor="start", color=C.TEAL, weight="bold")
    f.note(24, 340, 890, 40, "「3拍」は説明のための数。本当の待ちの長さは、CPUによって違う。最後に a＋b＋c＋d をまとめる")
    f.save(OUT / "cpu-chain-how.svg", "足し算の待ちの図。足す先が1つだと8回の足し算が一列に並ぶ。足す先が4つだと、4本の列が同時に進み、全体が4分の1の長さになる")

    # 5. 足す先の数（実測）
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ks = ["acc1", "acc2", "acc4", "acc8"]
    xs = np.arange(4)
    for j, (key, col, lab) in enumerate((("-O1", C.CORAL, "cc -O1"), ("-O2", C.TEAL, "cc -O2"), ("-O2 -ffast-math", C.MUSTARD, "cc -O2 -ffast-math"))):
        v = [info["chain"][key][k] for k in ks]
        bs = ax.bar(xs + (j - 1) * 0.27, v, 0.26, color=col, label=lab)
        for b, val in zip(bs, v):
            ax.text(b.get_x() + b.get_width() / 2, val + 0.012, f"{val:.2f}", ha="center", fontsize=8.5)
    ax.set_xticks(xs); ax.set_xticklabels(["足す先1つ", "2つ", "4つ", "8つ"])
    ax.set_ylabel("足し算1回あたり（ナノ秒）"); ax.set_ylim(0, 0.65)
    ax.set_title("10万個の小数の合計。計算の量は同じでも、足す先を分けると速い", loc="left", fontsize=10.5)
    ax.legend(fontsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "cpu-chain.svg")


# ---------------------------------------------------------------- 002 メモリ
def l002():
    info = json.loads((ANS / "A01-COMP-002/experiment/memory.json").read_text(encoding="utf-8"))
    lv = info["levels"]
    l1 = int(info["hw.perflevel0.l1dcachesize"]) // 1024
    l2 = int(info["hw.perflevel0.l2cachesize"]) // (1 << 20)

    # 1. 階層（figlib）
    f = Fig(940, 430, "近いほど小さくて速い。遠いほど大きくて遅い（この教材のMacで測った値）")
    rows = [
        ("レジスタ", "数十個の値", "計算にそのまま使う", C.TEAL, C.WHITE),
        ("L1キャッシュ", f"{l1} KB", f"約 {lv['l1']:.1f} ナノ秒", C.TEAL_L, C.INK),
        ("L2キャッシュ", f"{l2} MB", f"約 {lv['l2']:.1f} ナノ秒", C.MUSTARD_L, C.INK),
        ("メインメモリ", "16 GB", f"約 {lv['mem']:.0f} ナノ秒", C.CORAL_L, C.INK),
    ]
    cx = 330
    for i, (name, size, t, fill, col) in enumerate(rows):
        w = 160 + i * 130
        y = 66 + i * 82
        f.box(cx - w / 2, y, w, 66, name, fill=fill, color=col, size=15, sub=size)
        f.text(cx + 330 - 40, y + 40, t, size=15, anchor="start", weight="bold", color=C.INK)
    f.arrow(870, 92, 870, 350, color=C.GRAY_D, sw=1.6)
    f.text(870, 80, "近い", size=13, color=C.GRAY_D)
    f.text(870, 372, "遠い", size=13, color=C.GRAY_D)
    f.note(24, 396 - 10, 890, 34, "大きさは sysctl の値（速いほうのコア）。時間は「ポインタをたどる」の実測。キャッシュとメモリの間は、128バイトずつ運ぶ")
    f.save(OUT / "mem-hier.svg", "記憶の階層の図。上からレジスタ、L1キャッシュ（128KB・約0.7ナノ秒）、L2キャッシュ（16MB・約2.7ナノ秒）、メインメモリ（16GB・約85ナノ秒）。下ほど大きく、遅い")

    plt = mpl_setup()

    # 2. ポインタをたどる
    ch = info["chase"]
    kb = np.array(ch["bytes"]) / 1024
    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.plot(kb, ch["random"], "o-", color=C.CORAL, lw=2, ms=4, label="実測：ばらばらの順にたどる")
    ax.plot(kb, ch["seq"], "s-", color=C.TEAL, lw=1.8, ms=3.5, label="実測：前から順にたどる")
    sm = info["sim_chase"]
    ax.plot(np.array(sm["bytes"]) / 1024, sm["ns"], "--", color=C.INK, lw=1.4, label="作ったキャッシュ（H1・H2）の見積もり")
    for x, lab in ((l1, f"L1 {l1}KB"), (l2 * 1024, f"L2 {l2}MB")):
        ax.axvline(x, color=C.GRAY_D, ls=":", lw=1.2)
        ax.text(x * 1.08, 0.33, lab, fontsize=9.5, color=C.GRAY_D)
    ax.annotate("ここにも段がある\n（キャッシュの大きさとは合わない）", (1448, 6.0), (300, 22), fontsize=9.5,
                arrowprops=dict(arrowstyle="->", color=C.INK, lw=1))
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ticks = [4, 16, 64, 256, 1024, 4096, 16384, 65536, 262144]
    ax.set_xticks(ticks); ax.set_xticklabels(["4KB", "16KB", "64KB", "256KB", "1MB", "4MB", "16MB", "64MB", "256MB"])
    ax.set_yticks([0.5, 1, 2, 5, 10, 20, 50, 100]); ax.set_yticklabels(["0.5", "1", "2", "5", "10", "20", "50", "100"])
    ax.set_ylim(0.3, 140)
    ax.set_xlabel("たどる範囲の大きさ"); ax.set_ylabel("1回読むのにかかる時間（ナノ秒、対数）")
    ax.set_title("範囲を大きくすると、速さが段になって落ちる。前から順なら、ほとんど落ちない", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "mem-chase.svg")

    # 3. 住所とセット（figlib）
    f = Fig(940, 470, "住所の一部で、入るセット（棚の段）が決まる")
    f.text(24, 74, "住所", size=14, anchor="start", weight="bold")
    parts = [("タグ（残り）", 300, C.GRAY), ("セットの番号", 180, C.MUSTARD_L), ("ラインの中の位置", 200, C.TEAL_L)]
    x = 90
    for lab, w, fill in parts:
        f.box(x, 54, w, 38, lab, fill=fill, size=13)
        x += w
    f.text(90 + 300 + 90, 110, "ここが同じ住所は、同じセットを取り合う", size=12, color=C.INK)
    f.text(90 + 480 + 100, 110, "128バイトの中のどこか", size=12, color=C.GRAY_D)
    # セット
    f.text(24, 160, "キャッシュ（例：8方向）", size=14, anchor="start", weight="bold")
    for r in range(6):
        y = 176 + r * 30
        f.text(80, y + 20, f"セット{r}" if r < 5 else "…", size=11.5, anchor="end")
        for w in range(8):
            fill = C.CORAL_L if r == 0 else C.WHITE
            f.rect(90 + w * 34, y, 30, 24, fill=fill, stroke=C.GRAY_D, rx=3, sw=1)
    f.text(90 + 4 * 34, 176 + 6 * 30 + 14, "1つのセットに入るのは8つまで", size=12, color=C.GRAY_D)
    # 表
    f.text(470, 160, "幅 2048 の表を、縦に読む", size=14, anchor="start", weight="bold")
    for r in range(5):
        y = 180 + r * 36
        f.rect(470, y, 300, 26, fill=C.WHITE, stroke=C.GRAY_D, rx=3, sw=1)
        f.rect(470, y, 22, 26, fill=C.CORAL_L, stroke=C.CORAL, rx=3, sw=1.4)
        f.text(780, y + 18, f"行{r}：住所 {r} × 16KB", size=11.5, anchor="start", mono=False)
    f.arrow(481, 182, 481, 352, color=C.CORAL, sw=2)
    f.note(470, 368, 440, 56, "16KB ずつ飛ぶと、セットの番号の部分が毎回同じ。\n全部がセット0を取り合い、8つを超えると追い出される")
    f.curve(470, 395, 370, 195, bend=-40, color=C.CORAL)
    f.save(OUT / "mem-sets.svg", "住所がタグ・セットの番号・ラインの中の位置に分かれる図。幅2048の表を縦に読むと、住所が16KBずつ飛び、すべての行が同じセットに入ろうとして追い出し合う様子")

    # 4. 表を読む順番
    mt = info["matrix"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    n = mt["n"]
    xs = np.arange(len(n))
    pow2 = [(k & (k - 1)) == 0 for k in n]
    ax.bar(xs - 0.2, mt["row"], 0.38, color=C.TEAL, label="行の順（横に読む）")
    ax.bar(xs + 0.2, mt["col"], 0.38, color=[C.CORAL if p else C.CORAL_L for p in pow2], edgecolor=C.CORAL, label="列の順（縦に読む）")
    ax.set_xticks(xs); ax.set_xticklabels([str(k) for k in n], fontsize=9)
    for i, p in enumerate(pow2):
        if p:
            ax.get_xticklabels()[i].set_color(C.CORAL); ax.get_xticklabels()[i].set_fontweight("bold")
    ax.set_xlabel("表の幅 N（赤い字は2のべき乗）"); ax.set_ylabel("1マスあたり（ナノ秒）")
    ax.set_title("実測：N×N の整数の表の合計（cc -O1）", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left")
    ax = axes[1]
    sm = info["sim_matrix"]
    xs = np.arange(len(sm["n"]))
    bottom = np.zeros(len(xs))
    for key, col, lab in (("from_l1", C.TEAL_L, "L1から"), ("from_l2", C.MUSTARD, "L2から"), ("from_mem", C.CORAL, "メモリから")):
        v = np.array(sm[key]) * 100
        ax.bar(xs, v, 0.6, bottom=bottom, color=col, edgecolor=C.GRAY_D, lw=0.6, label=lab)
        bottom += v
    ax.set_xticks(xs); ax.set_xticklabels([str(k) for k in sm["n"]])
    ax.set_ylim(0, 100); ax.set_ylabel("読んだデータの出どころ（%）")
    ax.set_xlabel("表の幅 N")
    ax.legend(fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    ax.set_title("作ったキャッシュ（ways は仮の値）：列の順に読む", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "mem-matrix.svg")


# ---------------------------------------------------------------- 004 バイナリ
def l004():
    import datetime
    info = json.loads((ANS / "A01-COMP-004/experiment/binary.json").read_text(encoding="utf-8"))
    data = (WS / "04-binary/data/register.bin").read_bytes()
    n = int.from_bytes(data[4:6], "big")
    fr = data[:6 + n + 4]

    # 1. フレームのバイトの地図（figlib）
    fields = [(0, 2, "目印", C.GRAY), (2, 1, "版・印", C.MUSTARD_L), (3, 1, "種類", C.MUSTARD_L), (4, 2, "長さ", C.MUSTARD_L),
              (6, 4, "時刻", C.TEAL_L), (10, 2, "店", C.TEAL_L), (12, 1, "レジ", C.TEAL_L), (13, 1, "品目数", C.TEAL_L)]
    k = fr[13]
    for i in range(k):
        o = 14 + 6 * i
        fields += [(o, 2, f"商品{i + 1}", C.CORAL_L), (o + 2, 1, "数量", C.CORAL_L), (o + 3, 3, "単価", C.CORAL_L)]
    fields.append((6 + n, 4, "CRC（リトル）", C.GRAY))
    per = 12
    cw, chh = 66, 40
    rows = (len(fr) + per - 1) // per
    f = Fig(940, 120 + rows * 92 + 70, "ログの最初のフレーム（売上）を、1バイトずつ読む")
    x0, y0 = 70, 70
    color_of = {}
    label_at = {}
    for st, ln, lab, col in fields:
        for b in range(st, st + ln):
            color_of[b] = col
        label_at[st] = (lab, ln)
    for b, v in enumerate(fr):
        r, c = divmod(b, per)
        x, y = x0 + c * cw, y0 + r * 92
        f.rect(x, y, cw - 4, chh, fill=color_of.get(b, C.WHITE), stroke=C.GRAY_D, rx=4, sw=1)
        f.text(x + (cw - 4) / 2, y + 26, f"{v:02x}", size=15, mono=True)
        f.text(x + (cw - 4) / 2, y - 6, str(b), size=9.5, color=C.GRAY_D)
    for st, (lab, ln) in label_at.items():
        b = st
        first = True
        while b < st + ln:
            r, c = divmod(b, per)
            take = min(st + ln - b, per - c)
            x1, x2 = x0 + c * cw, x0 + (c + take) * cw - 4
            y = y0 + r * 92 + chh + 4
            f.line(x1 + 2, y, x2 - 2, y, color=C.INK, sw=1.2)
            f.text((x1 + x2) / 2, y + 16, lab if first else "（続き）", size=11.5 if first else 10.5, color=C.INK if first else C.GRAY_D)
            first = False
            b += take
    for r in range(rows):
        f.text(x0 - 12, y0 + r * 92 + 26, f"{r * per:>3}", size=11, anchor="end", color=C.GRAY_D, mono=True)
    yb = y0 + rows * 92 + 8
    t = int.from_bytes(fr[6:10], "big")
    jst = datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=9)))
    items = []
    for i in range(k):
        o = 14 + 6 * i
        code = int.from_bytes(fr[o:o + 2], "big"); qty = int.from_bytes(fr[o + 2:o + 3], "big", signed=True); price = int.from_bytes(fr[o + 3:o + 6], "big")
        items.append(f"{code}×{qty}（{price}円）")
    f.note(24, yb, 890, 48, f"時刻 {t} ＝ {jst:%Y-%m-%d %H:%M:%S}（日本時間）　店 {int.from_bytes(fr[10:12], 'big')}・レジ {fr[12]}\n品目 " + "・".join(items))
    f.save(OUT / "bin-frame.svg", "最初のフレームの36バイトを16進数で並べ、目印・版と印・種類・長さ・時刻・店・レジ・品目数・各品目・CRCに色分けした図")

    # 2. エンディアン（figlib）
    e = info["endian"]
    bs = e["bytes"].split()
    f = Fig(940, 330, "同じ4バイトでも、どちらの端から読むかで、まったく違う数になる")
    def row(y, order, title, value, note, col):
        f.text(24, y - 12, title, size=14, anchor="start", weight="bold")
        seq = bs if order == "big" else bs[::-1]
        for i, b in enumerate(seq):
            f.box(40 + i * 80, y, 72, 44, b, fill=col, size=17, mono=True)
        f.text(40 + 4 * 80 + 20, y + 28, f"＝ 0x{''.join(seq)} ＝ {value:,}", size=15, anchor="start", mono=False)
        f.text(40 + 4 * 80 + 20, y + 52, note, size=12, anchor="start", color=C.GRAY_D)
    big_t = datetime.datetime.fromtimestamp(e["big"], datetime.timezone(datetime.timedelta(hours=9)))
    lit_t = datetime.datetime.fromtimestamp(e["little"], datetime.timezone(datetime.timedelta(hours=9)))
    row(80, "big", f"ビッグエンディアン（大きい桁が先）：ファイルの順のまま {' '.join(bs)}", e["big"], f"UNIX時間として → {big_t:%Y年%m月%d日 %H:%M}（日本時間）", C.TEAL_L)
    row(200, "little", "リトルエンディアン（小さい桁が先）：後ろから読む", e["little"], f"UNIX時間として → {lit_t:%Y年%m月%d日 %H:%M}（日本時間）", C.CORAL_L)
    f.note(24, 280, 890, 34, f"この教材のMacの CPU は、{e['byteorder']}（sys.byteorder の値）。でも、ファイルや通信の形式は、仕様書の決まりで読む")
    f.save(OUT / "bin-endian.svg", "4バイトの時刻をビッグエンディアンで読むと2026年7月1日、リトルエンディアンで読むと2056年になる図")

    # 3. ビットを取り出す（figlib）
    f = Fig(940, 300, "1バイトの中に、いくつもの情報を詰める：ずらす（>>）と、残す（&）")
    vf = fr[2]
    def bits(y, val, labels, title):
        f.text(24, y - 14, title, size=14, anchor="start", weight="bold")
        for i in range(8):
            bit = (val >> (7 - i)) & 1
            fill = labels[i][1]
            f.box(40 + i * 56, y, 50, 44, str(bit), fill=fill, size=18, mono=True)
            f.text(40 + i * 56 + 25, y + 62, f"ビット{7 - i}", size=10, color=C.GRAY_D)
    lab = [("", C.MUSTARD_L)] * 4 + [("", C.TEAL_L)] * 4
    bits(80, vf, lab, f"フレームの2バイト目：0x{vf:02x}")
    f.text(520, 92, f"版 ＝ b >> 4 ＝ {vf >> 4}", size=14, anchor="start", mono=True)
    fl = vf & 0x0F
    f.text(520, 116, f"印 ＝ b & 0x0F ＝ 0b{fl:04b}", size=14, anchor="start", mono=True)
    f.text(520, 140, f"返品 ＝ 印 & 1 → {bool(fl & 1)}、会員 ＝ 印 & 2 → {bool(fl & 2)}", size=12.5, anchor="start", mono=True)
    st = 0b1011_0001
    lab2 = [("", C.CORAL_L)] * 4 + [("", C.WHITE)] * 2 + [("", C.MUSTARD_L), ("", C.TEAL_L)]
    bits(190, st, lab2, "点検のフレームの状態の例：0xb1")
    f.text(520, 202, f"電池 ＝ s >> 4 ＝ {st >> 4}（0〜15）", size=14, anchor="start", mono=True)
    f.text(520, 226, f"引き出し ＝ (s >> 1) & 1 ＝ {(st >> 1) & 1}", size=14, anchor="start", mono=True)
    f.text(520, 250, f"用紙が少ない ＝ s & 1 ＝ {st & 1}", size=14, anchor="start", mono=True)
    f.save(OUT / "bin-bits.svg", "1バイトを8つのビットに分けた図。上の4ビットが版、下の4ビットが印。点検の状態では上の4ビットが電池の残り、下の2ビットが引き出しと用紙")

    plt = mpl_setup()
    # 4. 気づけるか・速さ
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    kinds = list(info["detect"])
    ys = np.arange(len(kinds))
    s8 = [info["detect"][k]["sum8"] * 100 for k in kinds]
    c32 = [info["detect"][k]["crc32"] * 100 for k in kinds]
    ax.barh(ys - 0.2, s8, 0.38, color=C.MUSTARD, label="合計の下8ビット（sum8）")
    ax.barh(ys + 0.2, c32, 0.38, color=C.TEAL, label="CRC-32")
    for y_, v in zip(ys, s8):
        ax.text(v + 1, y_ - 0.2, f"{v:.1f}%", va="center", fontsize=8.5)
    for y_, v in zip(ys, c32):
        ax.text(v + 1, y_ + 0.2, f"{v:.0f}%", va="center", fontsize=8.5)
    ax.set_yticks(ys); ax.set_yticklabels(kinds, fontsize=9.5); ax.invert_yaxis()
    ax.set_xlim(0, 118); ax.set_xlabel("壊れたことに気づけた割合（各4,000回）")
    ax.set_title("フレームをわざと壊して、気づけるかを数える", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2)
    ax = axes[1]
    sp = info["speed"]
    names = list(sp)
    bars = ax.bar(range(3), [sp[k] for k in names], color=[C.CORAL, C.MUSTARD, C.TEAL])
    for b, k in zip(bars, names):
        ax.text(b.get_x() + b.get_width() / 2, sp[k] * 1.3, f"{sp[k]:.3g}", ha="center", fontsize=9)
    ax.set_yscale("log"); ax.set_ylim(0.01, 2000)
    ax.set_xticks(range(3)); ax.set_xticklabels([k.replace("（", "\n（") for k in names], fontsize=9)
    ax.set_ylabel("1バイトあたり（ナノ秒、対数）")
    ax.set_title("CRC-32 を計算する速さ（47KB のログ）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "bin-detect.svg")


# ---------------------------------------------------------------- 005 浮動小数点
def l005():
    from decimal import Decimal
    info = json.loads((ANS / "A01-COMP-005/experiment/float.json").read_text(encoding="utf-8"))

    # 1. 0.1 のビット（figlib）
    sgn, ex, fr = info["bits"]["0.1"]
    bstr = f"{sgn:01b}" + f"{ex:011b}" + f"{fr:052b}"
    f = Fig(940, 340, "0.1 を float にしたときの、64個のビット")
    cw = 13.4
    x0, y0 = 30, 70
    for i, b in enumerate(bstr):
        fill = C.CORAL_L if i == 0 else (C.MUSTARD_L if i < 12 else C.TEAL_L)
        f.rect(x0 + i * cw, y0, cw - 1.5, 30, fill=fill, stroke=C.GRAY_D, rx=2, sw=0.8)
        f.text(x0 + i * cw + (cw - 1.5) / 2, y0 + 20, b, size=10.5, mono=True)
    f.text(x0 + 6, y0 - 8, "符号", size=11.5, color=C.CORAL)
    f.brace(x0 + cw, x0 + 12 * cw - 1.5, y0 + 36, f"指数部 11ビット ＝ {ex}", size=11.5)
    f.brace(x0 + 12 * cw, x0 + 64 * cw - 1.5, y0 + 36, "仮数部 52ビット（1.の後ろの桁。1001 1001 … のくり返し）", size=11.5)
    f.text(30, 186, f"値 ＝ (−1)^符号 × 1.仮数部（2進数） × 2^(指数部 − 1023) ＝ 1.1001100110011…（2進数） × 2^({ex} − 1023)", size=13.5, anchor="start")
    exact = str(Decimal(0.1))
    f.text(30, 216, "10進数にすると、ちょうど：", size=13.5, anchor="start")
    f.text(30, 240, exact, size=12.5, anchor="start", mono=True, color=C.CORAL)
    f.note(24, 264, 890, 56, "1/10 は2進数では「0.000110011001100…」と終わらない。52ビットで切って丸めるので、0.1 より少しだけ大きい数になる。\n足すたびに、この小さなずれと、足し算の丸めが積もっていく")
    f.save(OUT / "float-bits.svg", "0.1をfloatにしたときの64ビット。符号1ビット、指数部11ビット、仮数部52ビットに色分けし、10進数に直すと0.1000000000000000055511…になることを示す図")

    plt = mpl_setup()
    # 2. 足し算の誤差と、数の間隔
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    ax = axes[0]
    rows = info["sum"]
    n = [r["n"] for r in rows]
    ax.loglog(n, [r["naive"] for r in rows], "o-", color=C.CORAL, lw=2, label="for 文で s += x")
    ax.axhspan(1e-17, 3e-17, color=C.TEAL_L)
    ax.text(n[0], 4e-17, "sum()・Kahan・math.fsum：どの n でも誤差 0（グラフの下の帯）", fontsize=9, color=C.TEAL)
    for r in rows[2::2]:
        ax.annotate(r["s_naive"], (r["n"], r["naive"]), (-8, 8), textcoords="offset points", fontsize=8, ha="right")
    ax.set_ylim(1e-17, 1e-2)
    ax.set_xlabel("0.1 を足す回数 n"); ax.set_ylabel("n ÷ 10 とのずれ（対数）")
    ax.set_title("0.1 を n 回足す：for 文では、ずれが積もる", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left")
    ax = axes[1]
    u = info["ulp"]
    ax.loglog([r["x"] for r in u], [r["ulp"] for r in u], "o-", color=C.TEAL, lw=1.8, ms=3.5)
    for x, lab in ((1e2, "100円"), (1e8, "1億円"), (2.0 ** 53, "2の53乗\n（約9000兆）")):
        ax.axvline(x, color=C.GRAY_D, ls=":", lw=1)
        ax.text(x * 1.3, 1e-15, lab, fontsize=9, color=C.GRAY_D)
    ax.axhline(1, color=C.CORAL, lw=1, ls="--")
    ax.text(1e-1, 2, "間隔が1を超えると、整数も表せなくなる", fontsize=9, color=C.CORAL)
    ax.set_xlabel("数の大きさ"); ax.set_ylabel("隣の float との間隔（ulp、対数）")
    ax.set_title("float の目盛りは、数が大きいほど粗い", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "float-sum.svg")

    # 3. 桁落ち
    v = info["var"]
    fig, ax = plt.subplots(figsize=(11, 4.0))
    offs = [max(r["offset"], 1) for r in v]
    ax.semilogx(offs, [r["naive"] for r in v], "o-", color=C.CORAL, lw=2, label="（2乗の平均）−（平均の2乗）")
    ax.semilogx(offs, [r["two_pass"] for r in v], "s-", color=C.TEAL, lw=2, label="平均を先に求めて、差の2乗の平均")
    ax.axhline(v[0]["true"], color=C.GRAY_D, ls=":", lw=1)
    ax.axvline(1.78e9, color=C.GRAY_D, ls=":", lw=1)
    ax.text(1.78e9 * 0.8, 120, "UNIX時間の\n大きさ", fontsize=9, ha="right", color=C.GRAY_D)
    for r in v:
        if r["offset"] in (1e8, 1.78e9, 1e10):
            ax.annotate(f"{r['naive']:.0f}", (max(r["offset"], 1), r["naive"]), (6, 6), textcoords="offset points", fontsize=9, color=C.CORAL)
    ax.set_ylim(-50, 1150)
    ax.set_xlabel("すべての値に足した数（ずらし）"); ax.set_ylabel("求めた分散（本当は約897）")
    ax.set_title("同じばらつきのデータでも、値が大きいと、引き算で桁が消える", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "float-var.svg")

    # 4. 丸め（figlib）
    f = Fig(940, 360, "「四捨五入」のつもりが、そうならない2つの理由")
    f.text(24, 70, "① round() は、ちょうど半分なら偶数のほうへ寄せる", size=14, anchor="start", weight="bold")
    heads = ["値", "round()", "四捨五入（ROUND_HALF_UP）"]
    xs_ = [40, 200, 360]
    for x, h in zip(xs_, heads):
        f.text(x, 100, h, size=12.5, anchor="start", color=C.GRAY_D)
    for i, r in enumerate(info["round"][:4]):
        y = 126 + i * 26
        diff = str(r["round"]) != r["half_up"]
        f.text(xs_[0], y, r["x"], size=13.5, anchor="start", mono=True)
        f.text(xs_[1], y, str(r["round"]), size=13.5, anchor="start", mono=True, color=C.CORAL if diff else C.INK)
        f.text(xs_[2], y, r["half_up"], size=13.5, anchor="start", mono=True)
    f.text(560, 70, "② 2.675 は、float では 2.675 より少し小さい", size=14, anchor="start", weight="bold")
    f.line(580, 170, 900, 170, color=C.INK, sw=1.5)
    for xv, lab in ((600, "2.67"), (740, "2.675"), (880, "2.68")):
        f.line(xv, 162, xv, 178, color=C.INK, sw=1.5)
        f.text(xv, 198, lab, size=12.5, mono=True)
    f.circle(732, 170, 6, fill=C.CORAL, stroke=C.CORAL)
    f.text(732, 150, "float の 2.675", size=11.5, color=C.CORAL)
    f.text(560, 232, "2.674999999999999822…", size=12.5, anchor="start", mono=True, color=C.CORAL)
    f.text(560, 256, f"round(2.675, 2) → {info['round'][4]['round']}", size=13, anchor="start", mono=True)
    f.text(560, 280, f"Decimal('2.675') を四捨五入 → {info['round'][4]['half_up']}", size=13, anchor="start", mono=True)
    f.note(24, 296, 890, 52, f"お金は、文字列から作った Decimal で、決まりの丸め方を指定して計算する。\n税抜き1〜10,000円に10%の税を足すと、{info['tax_diff'] * 100:.1f}% の金額で、round() と四捨五入の結果が違った")
    f.save(OUT / "float-round.svg", "round関数がちょうど半分を偶数に寄せる表と、2.675がfloatでは2.675より少し小さいため2.67に丸められる数直線の図")


# ---------------------------------------------------------------- 006 Unicode
def l006():
    info = json.loads((ANS / "A01-COMP-006/experiment/unicode.json").read_text(encoding="utf-8"))

    # 1. 文字・コードポイント・バイト（figlib）
    rows = info["lengths"]
    f = Fig(940, 430, "見た目の1文字と、コードポイントと、バイト")
    f.text(210, 66, "コードポイント（Unicode の番号）", size=12.5, color=C.GRAY_D, anchor="start")
    for x, h in ((730, "len()"), (810, "UTF-8"), (885, "UTF-16")):
        f.text(x, 66, h, size=12.5, color=C.GRAY_D)
    y = 84
    for r in rows:
        f.text(30, y + 22, r["label"], size=13.5, anchor="start")
        x = 210
        for cp in r["points"]:
            w = 84 if len(cp) > 6 else 70
            zw = cp == "U+200D"
            f.box(x, y + 4, w, 30, cp, fill=C.MUSTARD_L if zw else (C.CORAL_L if cp in ("U+3099", "U+FF9E", "U+0301") else C.TEAL_L),
                  stroke=C.GRAY_D, size=11, mono=True)
            x += w + 6
        same = r["label"].startswith("ガ") or r["label"].startswith("ｶ")
        for xx, v in ((730, r["len"]), (810, r["utf8"]), (885, r["utf16"])):
            f.text(xx, y + 24, str(v), size=14, mono=True, color=C.INK)
        y += 46
    f.note(24, 366, 890, 50, "どれも画面では1文字に見える（家族の絵文字も1つの絵）。でも、Python の len()、UTF-8 のバイト数、\nJavaScript の length（UTF-16）は、それぞれ違う数になる。赤は前の文字にくっつく記号、黄色は絵文字をつなぐ見えない文字（ゼロ幅接合子）")
    f.save(OUT / "uni-bytes.svg", "見た目は1文字の6つの例について、コードポイントの並びと、len、UTF-8のバイト数、UTF-16の単位の数を並べた表")

    # 2. NFC と NFKC（figlib）
    f = Fig(940, 400, "NFC と NFKC で、何が変わるか")
    for x, h in ((60, "元の文字"), (260, "NFC"), (460, "NFKC"), (640, "比べる鍵に使うと")):
        f.text(x, 66, h, size=12.5, color=C.GRAY_D, anchor="start")
    verdict = {"ｶﾞ": ("同じ人を見つけられる", C.TEAL), "ＡＢＣ１２３": ("同じ人を見つけられる", C.TEAL),
               "①": ("意味が変わる（表示には使わない）", C.CORAL), "㈱": ("意味が変わる（表示には使わない）", C.CORAL),
               "x²": ("意味が変わる（表示には使わない）", C.CORAL), "ﬁ": ("同じ人を見つけられる", C.TEAL),
               "™": ("意味が変わる（表示には使わない）", C.CORAL), "Ⅳ": ("場合による", C.GRAY_D),
               "～": ("場合による", C.GRAY_D), "\u3000": ("同じ人を見つけられる", C.TEAL)}
    y = 92
    for a, b, c in info["nfkc"]:
        show = lambda t: "（全角スペース）" if t == "\u3000" else ("（半角スペース）" if t == " " else t)
        f.text(60, y, show(a), size=14.5, anchor="start")
        f.text(260, y, show(b), size=14.5, anchor="start", color=C.GRAY_D if a == b else C.CORAL)
        f.text(460, y, show(c), size=14.5, anchor="start", color=C.GRAY_D if a == c else C.TEAL)
        v, col = verdict.get(a, ("", C.INK))
        f.text(640, y, v, size=12.5, anchor="start", color=col)
        y += 27
    f.note(24, 368 - 4, 890, 30, "NFC は、見た目も意味も同じ並べ方をそろえるだけ。NFKC は、互換の文字まで1つにまとめる。保存は NFC、比べる鍵は NFKC")
    f.save(OUT / "uni-forms.svg", "半角カナ、全角英数字、丸数字、株の記号、上付きの2などを、NFCとNFKCに変換した結果と、比べる鍵に使えるかを並べた表")

    # 3. 重なりを見つけた数（matplotlib）
    plt = mpl_setup()
    st = info["steps"]
    total = info["truth"]["n_groups"]
    fig, ax = plt.subplots(figsize=(11, 4.2))
    names = [x["name"].replace("\\D", "\\D") for x in st]
    yy = list(range(len(st)))[::-1]
    cap = 170
    for y, x in zip(yy, st):
        ax.barh(y, x["correct"], color=C.TEAL, height=0.6)
        ax.barh(y, min(x["wrong"], cap - x["correct"]), left=x["correct"], color=C.CORAL, height=0.6)
        lab = f"{x['correct']}組 正しい" + (f"・{x['wrong']}組 まちがい" if x["wrong"] else "")
        ax.text(min(x["groups"], cap) + 2, y, lab, va="center", fontsize=9.5)
    ax.axvline(total, color=C.GRAY_D, ls=":", lw=1)
    ax.text(total + 3, len(st) - 1, f"← 本当の重なり {total}組", fontsize=9, va="center", color=C.GRAY_D)
    ax.set_yticks(yy, names, fontsize=9.5)
    ax.set_xlim(0, cap + 95)
    ax.set_xlabel("見つけた組の数（まちがいの棒は 170 で切っている）")
    ax.set_title("鍵を1段ずつ強くすると、見つかる重なりが増える。電話を見ないと、別の人をまとめてしまう", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "uni-dedupe.svg")


# ---------------------------------------------------------------- 007 Python の中身
def l007():
    info = json.loads((ANS / "A01-COMP-007/experiment/pyvm.json").read_text(encoding="utf-8"))

    # 1. ソースから実行まで（figlib）
    f = Fig(940, 380, "Python のプログラムが動くまで")
    f.box(20, 70, 190, 96, "ソース", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="s += p[i] * q[i]")
    f.box(260, 70, 190, 96, "構文木（AST）", fill=C.MUSTARD_L, stroke=C.GRAY_D, size=14, sub="ast.parse で見られる")
    f.box(500, 70, 190, 96, "バイトコード", fill=C.TEAL_L, stroke=C.GRAY_D, size=14, sub="dis で見られる")
    f.box(740, 70, 180, 96, "仮想マシン", fill=C.CORAL_L, stroke=C.GRAY_D, size=14, sub="1命令ずつ実行")
    for x in (210, 450, 690):
        f.arrow(x + 4, 118, x + 46, 118)
    f.text(235, 106, "読む", size=11, color=C.GRAY_D)
    f.text(475, 106, "翻訳", size=11, color=C.GRAY_D)
    f.text(715, 106, "渡す", size=11, color=C.GRAY_D)
    # 仮想マシンのループ
    f.text(30, 210, "仮想マシンの中は、ずっとこのくり返し：", size=13.5, anchor="start", weight="bold")
    steps = [("取り出す", "次の命令を読む"), ("見分ける", "命令の種類で\n分かれる"), ("実行する", "スタックの値を\n出し入れして計算")]
    x = 40
    for i, (a, b) in enumerate(steps):
        f.box(x, 228, 200, 70, a, fill=C.CORAL_L if i == 2 else C.WHITE, stroke=C.GRAY_D, size=13.5, sub=b.replace("\n", ""))
        if i < 2:
            f.arrow(x + 204, 263, x + 246, 263)
        x += 250
    f.curve(590, 302, 140, 302, bend=-30, color=C.GRAY_D)
    w = info["variants"][0]
    f.note(610, 312, 310, 54, f"Python 1命令：約{w['ns'] / w['ops']:.1f}ナノ秒\nH1 の minivm 1命令：約{info['ns_per_op']['minivm']:.0f}ナノ秒")
    f.save(OUT / "pyvm-flow.svg", "ソースが構文木、バイトコードになり、仮想マシンが命令を取り出す、見分ける、実行するをくり返す図")

    # 2. スタックの動き（figlib）
    code = [("PUSH 6", [6]), ("PUSH 7", [6, 7]), ("BINOP *", [42]), ("PUSH 2", [42, 2]), ("BINOP -", [40]), ("RETURN", [])]
    f = Fig(940, 300, "6 × 7 − 2 を、スタックで計算する")
    x = 26
    for k, (ins, st) in enumerate(code):
        f.text(x + 66, 70, ins, size=13, mono=True, weight="bold")
        f.rect(x + 16, 86, 100, 150, fill=C.WHITE, stroke=C.GRAY_D, rx=4)
        for j, v in enumerate(st):
            f.box(x + 24, 200 - j * 40, 84, 32, str(v), fill=C.TEAL_L if j < len(st) - 1 else C.MUSTARD_L, stroke=C.GRAY_D, size=14, mono=True)
        if k == len(code) - 1:
            f.text(x + 66, 160, "40 を返す", size=13, color=C.CORAL)
        if k < len(code) - 1:
            f.arrow(x + 122, 160, x + 146, 160, color=C.GRAY_D)
        x += 150
    f.note(24, 250, 890, 36, "PUSH は値を上に積み、BINOP は上の2つを取り出して計算し、結果を積む。黄色がいちばん上。Python のバイトコードも、同じしくみで動く")
    f.save(OUT / "pyvm-stack.svg", "6かける7ひく2を、PUSHとBINOPの6つの命令で計算するときの、スタックの中身の移り変わり")

    # 3. 速さ（matplotlib）
    plt = mpl_setup()
    v = info["variants"]
    ns = info["ns_per_iter"]
    rows = [("C（-O1）", ns["C (-O1)"], None, C.TEAL), ("NumPy（a @ b）", ns["NumPy"], None, C.TEAL)]
    for x in sorted(v, key=lambda r: r["ns"]):
        rows.append((f"Python：{x['name']}", x["ns"], x["ops"], C.MUSTARD))
    rows.append(("minivm（H1）で while", ns["minivm"], info["ops_per_iter_vm"], C.CORAL))
    fig, ax = plt.subplots(figsize=(11, 4.4))
    yy = list(range(len(rows)))[::-1]
    for y, (name, t, ops, col) in zip(yy, rows):
        ax.barh(y, t, color=col, height=0.6)
        lab = f"{t:.2f} ns" if t < 1 else f"{t:.0f} ns"
        if ops is not None:
            lab += f"（1回あたり {ops:.0f} 命令）" if ops >= 1 else "（ループは C の中）"
        ax.text(t * 1.15, y, lab, va="center", fontsize=9.5)
    ax.set_xscale("log")
    ax.set_xlim(0.1, 30000)
    ax.set_yticks(yy, [r[0] for r in rows], fontsize=9.5)
    ax.set_xlabel("1要素あたりの時間（ナノ秒、対数）")
    ax.set_title(f"同じ「p[i] × q[i] の合計」（{200000:,}要素）。Python の速さは、実行する命令の数でほぼ決まる", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "pyvm-speed.svg")


# ---------------------------------------------------------------- 003 並行と並列
def l003():
    runs = json.loads((ANS / "A01-COMP-003/experiment/bench.json").read_text())
    g, ft = runs[0], runs[1]

    # 1. 時間の使い方
    f = Fig(1000, 470, "待つ仕事と、CPU の仕事。何を重ねられるかが違う")
    def lane(y, label, blocks, note=None):
        f.text(200, y + 17, label, size=11, anchor="end")
        for x0, w, kind in blocks:
            col = {"cpu": C.TEAL, "wait": C.MUSTARD_L, "idle": C.GRAY}[kind]
            f.rect(210 + x0, y, w, 24, fill=col, stroke=C.WHITE, rx=2)
        if note:
            f.text(980, y + 17, note, size=10, anchor="end", color=C.GRAY_D)
    f.text(40, 70, "待つ仕事（店 3 軒に聞く）", size=12, anchor="start", weight="bold")
    lane(84, "順に", [(i * 140, 10, "cpu") for i in range(3)] + [(i * 140 + 10, 130, "wait") for i in range(3)], "待つあいだ何もしない")
    for k in range(3):
        lane(116 + k * 28, f"スレッド・asyncio {k + 1}", [(k * 12, 10, "cpu"), (k * 12 + 10, 130, "wait")], "待ちを重ねる" if k == 0 else None)
    f.text(40, 236, "CPU の仕事（明細を 3 つ集計）", size=12, anchor="start", weight="bold")
    lane(250, "GIL のあるスレッド", [(i * 50, 50, "cpu" if i % 3 == k else "idle") for k in range(1) for i in range(12)], "1 本ずつ交代")
    for k in range(3):
        lane(282 + k * 28, f"プロセス・GIL なし {k + 1}", [(0, 200, "cpu")], "本当に同時" if k == 0 else None)
    f.rect(210, 392, 14, 14, fill=C.TEAL, stroke=C.TEAL)
    f.text(230, 404, "CPU で計算", size=10, anchor="start")
    f.rect(330, 392, 14, 14, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(350, 404, "相手を待つ", size=10, anchor="start")
    f.rect(450, 392, 14, 14, fill=C.GRAY, stroke=C.GRAY)
    f.text(470, 404, "GIL の順番待ち", size=10, anchor="start")
    f.note(210, 420, 700, 36, "並行（concurrency）：待ちを重ねて、全体を早く終える。並列（parallelism）：いくつもの CPU で同時に計算する", size=10.5)
    f.save(OUT / "conc-timeline.svg", "待つ仕事はスレッドやasyncioで待ちを重ねられる。CPUの仕事はGILのあるスレッドでは交代になり、プロセスかGILなしなら同時に動く")

    # 2. 測った結果
    f = Fig(1000, 430, f"このパソコン（速いコア 4・省電力コア 6）で測った時間（秒）")
    rows = [("待つ仕事：順に", g["io"]["serial"], C.GRAY_D), ("　スレッド 16", g["io"]["threads_16"], C.TEAL), ("　asyncio 20", g["io"]["async_20"], C.TEAL),
            ("CPU：順に（GIL あり）", g["cpu"]["serial"], C.GRAY_D), ("　スレッド 8（GIL あり）", g["cpu"]["threads_8"], C.CORAL), ("　プロセス 8（GIL あり）", g["cpu"]["processes_8"], C.TEAL),
            ("CPU：順に（GIL なし）", ft["cpu"]["serial"], C.GRAY_D), ("　スレッド 8（GIL なし）", ft["cpu"]["threads_8"], C.TEAL)]
    for i, (lab, v, col) in enumerate(rows):
        y = 60 + i * 34
        f.text(250, y + 18, lab, size=11, anchor="end")
        w = v / 5.0 * 300
        f.rect(260, y + 4, w, 22, fill=col, stroke=col, rx=2)
        f.text(266 + w, y + 20, f"{v:.2f}", size=10.5, anchor="start")
    X = lambda n: 690 + (n - 1) / 7 * 270
    Y = lambda v: 360 - v / 8 * 270
    f.rect(690, 90, 270, 270, fill=C.WHITE, stroke=C.GRAY)
    f.text(825, 76, "並べる数と速さの倍率（CPU の仕事）", size=11, weight="bold")
    f.line(X(1), Y(1), X(8), Y(8), color=C.GRAY_D, dash="4,4")
    f.text(X(8) - 4, Y(8) + 16, "理想", size=9.5, anchor="end", color=C.GRAY_D)
    for run, col, lab in ((g, C.TEAL, "プロセス（GIL あり）"), (ft, C.CORAL, "スレッド（GIL なし）")):
        pts = [(int(n), v) for n, v in run["scaling"]["speedup"].items()]
        f.path("M" + " L".join(f"{X(n):.1f},{Y(v):.1f}" for n, v in pts), stroke=col, sw=2.2)
        for n, v in pts:
            f.circle(X(n), Y(v), 3.5, fill=col, stroke=col)
        f.text(X(8) + 2, Y(pts[-1][1]) - 6 if col == C.TEAL else Y(pts[-1][1]) + 14, f"{pts[-1][1]} 倍", size=9.5, anchor="end", color=col)
    for n in (1, 2, 4, 6, 8):
        f.text(X(n), 376, str(n), size=9.5, color=C.GRAY_D)
    f.text(825, 394, "並べる数", size=9.5, color=C.GRAY_D)
    f.text(690, 410, "赤：スレッド（GIL なし）　青：プロセス（GIL あり）", size=9.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "conc-bench.svg", "待つ仕事は順に4.73秒がスレッドで0.38秒、asyncioで0.29秒。CPUの仕事はGILありのスレッドで速くならず、プロセスとGILなしのスレッドで速くなるが、8つ並べても2倍あまり")

    # 3. 数え落とし
    f = Fig(1000, 360, "鍵なしで 1 つの数を増やすと、数え落とす（8 スレッド × 20 万回 ＝ 160 万）")
    steps = [("A：読む", "n = 5", 0), ("B：読む", "n = 5", 1), ("A：足して書く", "n = 6", 0), ("B：足して書く", "n = 6", 1)]
    for i, (lab, val, who) in enumerate(steps):
        x = 60 + i * 120
        y = 80 + who * 60
        f.rect(x, y, 110, 44, fill=C.TEAL_L if who == 0 else C.MUSTARD_L, stroke=C.GRAY, rx=4)
        f.text(x + 55, y + 18, lab, size=10.5, weight="bold")
        f.text(x + 55, y + 35, val, size=10.5)
    f.text(300, 230, "2 回足したのに、6 にしかならない（1 回分が消えた）", size=11, color=C.CORAL)
    rc_g, rc_f = g["race"], ft["race"]
    items = [("GIL あり：鍵なし", rc_g["unsafe"]), ("GIL なし：鍵なし", rc_f["unsafe"]), ("GIL なし：鍵あり", rc_f["locked"]), ("GIL なし：自分の分を足す", rc_f["local"])]
    for i, (lab, v) in enumerate(items):
        y = 70 + i * 50
        f.text(720, y + 18, lab, size=11, anchor="end")
        w = v / 1_600_000 * 220
        col = C.CORAL if v < 1_600_000 else C.TEAL
        f.rect(730, y + 4, w, 24, fill=col, stroke=col, rx=2)
        f.text(736 + w if w < 160 else 734 + w - 6, y + 21, f"{v:,}", size=10.5, anchor="start" if w < 160 else "end", color=C.INK if w < 160 else C.WHITE)
    t = rc_f
    f.text(720, 300, f"かかった秒（GIL なし）：鍵なし {ft['race_time']['unsafe']}・鍵あり {ft['race_time']['locked']}・自分の分 {ft['race_time']['local']}", size=10, color=C.GRAY_D)
    f.text(720, 320, "GIL ありで合っていたのは、たまたま。保証ではない", size=10, color=C.GRAY_D)
    f.save(OUT / "conc-race.svg", "鍵なしで増やすと、GILありでは160万で合ったが、GILなしでは26万あまりに減った。鍵ありと自分の分を足す方法は160万で正しい")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
