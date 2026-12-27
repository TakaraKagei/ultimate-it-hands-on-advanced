"""16章の図を作る。 python 2-materials/tools/figs/ch16.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/16-arch/img"
ANS = ROOT / "2-materials/answers/advanced/arch"


def pct(values, p):
    s = sorted(values)
    return s[max(1, -(-p * len(s) // 100)) - 1]


# ---------------------------------------------------------------- 001 非機能要件を数字にする
def l001():
    d = json.loads((ANS / "A01-ARCH-001/experiment/estimate.json").read_text(encoding="utf-8"))
    fo = json.loads((ANS / "A01-ARCH-001/experiment/fanout.json").read_text(encoding="utf-8"))

    # 1. 山の高さ
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.5, 1]})
    pm = [x / 60 for x in d["per_min"]]
    ax.plot([i / 60 for i in range(len(pm))], pm, color=C.TEAL, linewidth=0.9)
    ax.axhline(d["avg_rps"], color=C.GRAY_D, linestyle=":")
    ax.axhline(d["avg_rps"] * 3, color=C.MUSTARD, linestyle="--")
    ax.text(0.3, d["avg_rps"] + 3, f"平均 {d['avg_rps']:.0f}", fontsize=9, color=C.GRAY_D)
    ax.text(0.3, d["avg_rps"] * 3 + 3, f"平均 × 3 ＝ {d['avg_rps'] * 3:.0f}", fontsize=9, color=C.MUSTARD)
    ax.set_xticks(range(0, 25, 3))
    ax.set_xlabel("時")
    ax.set_ylabel("1 秒あたりの頼み（1 分ごとの平均）")
    ax.set_title("1 日の形：昼に山がある", loc="left", fontsize=10.5)
    ps = d["noon_per_sec"][:300]
    ax2.plot(range(len(ps)), ps, color=C.CORAL, linewidth=0.9)
    ax2.axhline(240, color=C.TEAL, linestyle="--")
    ax2.text(298, 270, "2 台の 6 割（240）", fontsize=9, color=C.TEAL, ha="right")
    ax2.set_xlabel("12:00 からの秒")
    ax2.set_ylabel("1 秒の頼み")
    ax2.set_title(f"12 時ちょうど：お知らせで {max(d['noon_per_sec'])} 件/秒", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "nfr-peaks.svg")

    # 2. ファンアウト
    single = fo["single_calls"]
    p_slow = sum(t > 100 for t in single) / len(single)
    ns = ["1", "5", "20"]
    meas = [sum(t > 100 for t in fo["fanout"][n]) / len(fo["fanout"][n]) * 100 for n in ns]
    calc = [(1 - (1 - p_slow) ** int(n)) * 100 for n in ns]
    p50 = [pct(fo["fanout"][n], 50) for n in ns]
    p99 = [pct(fo["fanout"][n], 99) for n in ns]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    x = range(len(ns))
    ax.bar([i - 0.18 for i in x], meas, width=0.36, color=C.CORAL, label="測った値")
    ax.bar([i + 0.18 for i in x], calc, width=0.36, color=C.TEAL_L, edgecolor=C.TEAL, label="計算 1−(1−p)^N")
    for i in x:
        ax.text(i - 0.18, meas[i] + 0.6, f"{meas[i]:.1f}", ha="center", fontsize=9)
        ax.text(i + 0.18, calc[i] + 0.6, f"{calc[i]:.1f}", ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"N={n}" for n in ns])
    ax.set_ylabel("100 ms を超えた割合（%）")
    ax.set_title(f"1 回の呼び出しが遅いのは {p_slow:.1%}", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, frameon=False)
    ax2.plot(ns, p50, marker="o", color=C.TEAL, label="p50")
    ax2.plot(ns, p99, marker="o", color=C.CORAL, label="p99")
    for i in x:
        ax2.text(i, p99[i] + 8, f"{p99[i]:.0f}", ha="center", fontsize=9)
        ax2.text(i, p50[i] - 18, f"{p50[i]:.0f}", ha="center", fontsize=9)
    ax2.set_ylim(-25, 260)
    ax2.set_xlabel("同時に呼ぶ API の数 N")
    ax2.set_ylabel("画面 1 回の遅さ（ms）")
    ax2.set_title("平均ではなく、いちばん遅いものを待つ", loc="left", fontsize=10.5)
    ax2.legend(fontsize=9, frameon=False)
    fig.tight_layout()
    mpl_save(fig, OUT / "nfr-fanout.svg")

    # 3. 可用性の直列
    av = d["availability"]
    f = Fig(1000, 350, "全部が動かないと注文できない（直列）なら、全体は部品より低くなる")
    xs = [30, 270, 510, 750]
    for x_, (name, a) in zip(xs, av["chain"].items()):
        f.box(x_, 70, 210, 70, name, fill=C.WHITE, stroke=C.GRAY_D, size=13, sub=f"{a:.2%}")
    for x_ in xs[:-1]:
        f.arrow(x_ + 210, 105, x_ + 240, 105)
    f.box(30, 175, 450, 70, f"全体 {av['serial']:.2%}", fill=C.CORAL_L, stroke=C.CORAL, size=14,
          sub=f"30 日で約 {(1 - av['serial']) * 43200:.0f} 分止まる（目標 99.9% なら 43 分まで）")
    f.box(520, 175, 450, 70, f"API を 2 台にしても {av['two_api']:.2%}", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=14,
          sub=f"約 {(1 - av['two_api']) * 43200:.0f} 分。決済（99.9%）だけで 43 分を使い切る")
    f.note(30, 268, 940, 58, "目標を守るには、弱い部品を並べる（並列）か、決済が止まっても注文だけ受けて、\nあとで払ってもらう道を作る（直列から外す）。目標を決めると、設計が決まる", size=12)
    f.save(OUT / "nfr-avail.svg", "ロードバランサ、API、データベース、決済の4つが直列だと全体は99.74%で、30日に約112分止まる。APIを2台にしても99.84%で、決済だけで目標の43分を使い切る")


if __name__ == "__main__":
    names = sys.argv[1:] or [k[1:] for k in dir() if k.startswith("l0")]
    for n in names:
        globals()[f"l{n}"]()
        print(f"l{n} を作りました")
