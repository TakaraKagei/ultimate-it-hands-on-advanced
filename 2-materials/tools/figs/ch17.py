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


if __name__ == "__main__":
    names = sys.argv[1:] or [k[1:] for k in dir() if k.startswith("l0")]
    for n in names:
        globals()[f"l{n}"]()
        print(f"l{n} を作りました")
