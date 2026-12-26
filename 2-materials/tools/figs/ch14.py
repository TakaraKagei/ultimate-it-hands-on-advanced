"""14章の図を作る。 python 2-materials/tools/figs/ch14.py [レッスン番号...]"""

import re
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/14-aiml/img"
ANS = ROOT / "2-materials/answers/advanced/aiml"
WS = ROOT / "1-workspace/14-aiml"


def mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 勾配ブースティング
def l001():
    import json

    info = json.loads((ANS / "A01-AIML-001/experiment/boosting.json").read_text(encoding="utf-8"))
    sales = mod(WS / "01-boosting/sales.py", "sales")
    sys.modules["sales"] = sales
    T = mod(ANS / "A01-AIML-001/tree.py", "tree001")
    plt = mpl_setup()
    d = sales.load()
    dev, test = sales.split(d, "2025-07-01")

    # 1. 木を足していくと（作った例：気温とアイスドリンクの杯数）
    rng = np.random.default_rng(0)
    xt = rng.uniform(0, 35, 400)
    yt = 20 + 0.8 * xt + 7 * np.maximum(0, xt - 22) - 9 * np.maximum(0, xt - 31) + rng.normal(0, 6, 400)
    m = T.GBDT(n_trees=300, lr=0.3, max_depth=1, min_leaf=10).fit(xt[:, None], yt)
    grid_x = np.linspace(0, 35, 400)[:, None]
    st = m.staged(grid_x)
    stt = m.staged(xt[:, None])
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.2), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    for c, k in enumerate((1, 3, 10, 100)):
        ax = axes[0][c]
        ax.scatter(xt, yt, s=5, color=C.GRAY_D, alpha=0.5, linewidths=0)
        ax.plot(grid_x[:, 0], st[k], color=C.CORAL, lw=2.2)
        ax.set_title(f"木 {k} 本", fontsize=10.5)
        ax.set_ylim(0, 130)
        r = yt - stt[k]
        ax = axes[1][c]
        ax.scatter(xt, r, s=5, color=C.TEAL, alpha=0.55, linewidths=0)
        ax.axhline(0, color=C.INK, lw=0.8)
        ax.set_ylim(-45, 45)
        ax.set_xlabel("気温（℃）")
        ax.text(0.03, 0.9, f"平均の外れ {np.abs(r).mean():.1f}", transform=ax.transAxes, fontsize=9)
    axes[0][0].set_ylabel("アイスドリンクの杯数")
    axes[1][0].set_ylabel("残った外れ")
    fig.suptitle("作った例：気温からアイスドリンクの杯数を当てる。上：予測（深さ1の木を、学習率0.3で足していく）。下：次の木が当てる、残った外れ", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    mpl_save(fig, OUT / "boost-steps.svg")

    # 2. 比べる相手と、木の数・学習率
    fig = plt.figure(figsize=(12, 4.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.25])
    ax = fig.add_subplot(gs[0])
    names = list(info["models"])
    vals = [info["models"][k] for k in names]
    cols = [C.GRAY_D] * 2 + [C.MUSTARD] + [C.TEAL_L] * 2 + [C.TEAL]
    bars = ax.barh(range(len(names)), vals, color=cols, edgecolor=[C.GRAY_D] * 5 + [C.TEAL])
    for b, v in zip(bars, vals):
        ax.text(v + 0.6, b.get_y() + b.get_height() / 2, f"{v:.1f}", va="center", fontsize=9.5)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=9.5); ax.invert_yaxis()
    ax.set_xlim(0, 58); ax.set_xlabel("2025年7月からの半年の、平均の外れ（人）")
    ax.set_title("いろいろな方法で、未来の半年を当てる", loc="left", fontsize=10.5)
    ax = fig.add_subplot(gs[1])
    for lr, col in (("0.3", C.CORAL), ("0.1", C.TEAL), ("0.03", C.MUSTARD)):
        c = info["curves"][lr]
        ax.plot(c["test"], color=col, lw=1.8, label=f"学習率 {lr}：未来の半年")
        ax.plot(c["train"], color=col, lw=1.2, ls="--", label=f"学習率 {lr}：学習に使ったデータ")
    ax.set_ylim(0, 50); ax.set_xlabel("木の数"); ax.set_ylabel("平均の外れ（人）")
    ax.set_title("木の数と学習率（深さ3）", loc="left", fontsize=10.5)
    ax.legend(fontsize=8, ncol=2, loc="upper right")
    fig.tight_layout()
    mpl_save(fig, OUT / "boost-curves.svg")

    # 3. 深さと組み合わせ
    it = info["interaction"]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    keys = ["本当の関係", "深さ1", "深さ3"]
    xs = np.arange(len(keys))
    for off, cond, col in ((-0.18, "晴れ", C.MUSTARD), (0.18, "雨", C.TEAL)):
        v = [it[k][cond] for k in keys]
        bs = ax.bar(xs + off, v, 0.34, color=col, label=f"{cond}の日")
        for b, val in zip(bs, v):
            ax.text(b.get_x() + b.get_width() / 2, val + 2, f"{val:.0f}", ha="center", fontsize=9.5)
    ax.set_xticks(xs); ax.set_xticklabels(["本当の関係\n（データを作った式）", "深さ1の木\n（1つの列で分けるだけ）", "深さ3の木"])
    ax.set_ylabel("週末に増える来店数（人）"); ax.set_ylim(0, 105)
    ax.set_title("週末の増え方は、雨だと小さい。深さ1では、その違いを表せない", loc="left", fontsize=10.5)
    ax.legend(fontsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "boost-depth.svg")

    # 4. 検証の分け方（図解）
    f = Fig(960, 330, "検証の分け方：シャッフルすると、未来の行で学習してしまう")
    cw, x0 = 26, 170
    rng = np.random.default_rng(3)
    f.text(30, 92, "シャッフル", size=13.5, anchor="start", weight="bold", color=C.CORAL)
    f.text(30, 110, "（k分割）", size=11.5, anchor="start", color=C.GRAY_D)
    for r in range(2):
        val = set(rng.choice(24, 5, replace=False).tolist())
        for i in range(24):
            f.rect(x0 + i * cw, 76 + r * 34, cw - 3, 26, fill=C.CORAL if i in val else C.TEAL_L, stroke=C.WHITE, rx=3, sw=1)
    f.text(30, 192, "時間の順", size=13.5, anchor="start", weight="bold", color=C.TEAL)
    f.text(30, 210, "（過去で学習）", size=11.5, anchor="start", color=C.GRAY_D)
    for r, end in enumerate((12, 16, 20)):
        for i in range(24):
            fill = C.TEAL_L if i < end else (C.CORAL if i < end + 4 else C.BOARD)
            f.rect(x0 + i * cw, 172 + r * 34, cw - 3, 26, fill=fill, stroke=C.GRAY if fill == C.BOARD else C.WHITE, rx=3, sw=1)
    f.arrow(x0, 290, x0 + 24 * cw - 3, 290, color=C.GRAY_D, label="")
    f.text(x0 + 12 * cw, 312, "日付の順（左が過去、右が未来）", size=11.5, color=C.GRAY_D)
    f.rect(x0 + 24 * cw + 28, 196, 18, 18, fill=C.TEAL_L, stroke=C.TEAL_L, rx=3)
    f.text(x0 + 24 * cw + 54, 210, "学習", size=12, anchor="start")
    f.rect(x0 + 24 * cw + 28, 226, 18, 18, fill=C.CORAL, stroke=C.CORAL, rx=3)
    f.text(x0 + 24 * cw + 54, 240, "検証", size=12, anchor="start")
    f.rect(x0 + 24 * cw + 28, 256, 18, 18, fill=C.BOARD, stroke=C.GRAY, rx=3)
    f.text(x0 + 24 * cw + 54, 270, "使わない", size=12, anchor="start")
    f.note(x0 + 24 * cw + 20, 76, 130, 92, "シャッフルだと、\n検証の日の前後が\n学習に入る", fill=C.CORAL_L, stroke=C.CORAL)
    f.save(OUT / "boost-splits.svg", "検証の分け方。シャッフルするk分割では、検証の日が日付の中にばらばらに散らばり、その前後の日が学習に入る。時間の順に分ける方法では、過去の日だけで学習し、すぐあとの期間で検証する。学習の範囲はだんだん広がる")

    # 5. 見積もりと、本当の未来
    fig = plt.figure(figsize=(12, 4.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.3])
    ax = fig.add_subplot(gs[0])
    cv = info["cv"]
    names = ["シャッフル\n（k分割）", "時間の順", "本当の未来\n（半年）"]
    vals = [cv["シャッフル"], cv["時間の順"], cv["本当の未来"]]
    bs = ax.bar(range(3), vals, color=[C.CORAL, C.TEAL, C.INK], width=0.6)
    for b, v in zip(bs, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.1f}", ha="center", fontsize=10)
    ax.set_xticks(range(3)); ax.set_xticklabels(names); ax.set_ylim(0, 34)
    ax.set_ylabel("平均の外れ（人）"); ax.set_title("同じ設定の外れを、分け方を変えて見積もる", loc="left", fontsize=10.5)
    ax = fig.add_subplot(gs[1])
    op = info["optimism"]
    ks = [o["k"] for o in op]
    ax.plot(ks, [o["best_cv"] for o in op], "o-", color=C.TEAL, lw=1.8, label="いちばん良い設定の、検証の外れ")
    ax.plot(ks, [o["real"] for o in op], "o-", color=C.INK, lw=1.8, label="その設定の、本当の未来の外れ")
    for o in op:
        ax.annotate(f"{o['best_cv']:.1f}", (o["k"], o["best_cv"]), (0, -14), textcoords="offset points", ha="center", fontsize=8.5, color=C.TEAL)
        ax.annotate(f"{o['real']:.1f}", (o["k"], o["real"]), (0, 7), textcoords="offset points", ha="center", fontsize=8.5)
    ax.set_xscale("log"); ax.set_xticks(ks); ax.set_xticklabels([str(k) for k in ks])
    ax.set_ylim(24, 32); ax.set_xlabel("試した設定の数（40個から選ぶ。300回の平均）"); ax.set_ylabel("平均の外れ（人）")
    ax.set_title("たくさん試すほど、検証の数字だけが良く見える", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper right")
    fig.tight_layout()
    mpl_save(fig, OUT / "boost-cv.svg")

    # 6. 木は外へ伸ばせない
    se = info["series"]
    dts = np.array(se["date"], dtype="datetime64[D]")
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), gridspec_kw={"width_ratios": [2.2, 1]})
    ax = axes[0]
    ax.plot(d["date"].astype("datetime64[D]"), d["y"], color=C.GRAY_D, lw=0.6, alpha=0.7, label="実際の来店数")
    ax.plot(dts, se["pred"], color=C.CORAL, lw=0.8, alpha=0.4, label="勾配ブースティングの予測")
    ax.axvline(np.datetime64("2025-07-01"), color=C.INK, ls=":", lw=1)
    ax.text(np.datetime64("2025-06-20"), 585, "ここから未来", ha="right", fontsize=9.5)
    w = 28
    roll = lambda v: np.convolve(v, np.ones(w) / w, mode="valid")  # noqa: E731
    ax.plot(d["date"].astype("datetime64[D]")[w - 1:], roll(d["y"]), color=C.INK, lw=1.8, label="実際（4週の平均）")
    ax.plot(dts[w - 1:], roll(np.array(se["pred"])), color=C.CORAL, lw=2.6, zorder=5, label="予測（4週の平均）")
    ax.set_ylabel("来店数"); ax.legend(fontsize=8.5, loc="upper left", ncol=2)
    ax.set_title("お店は少しずつ混んできている。予測は、未来でずっと低い", loc="left", fontsize=10.5)
    ax = axes[1]
    names = ["そのまま", "傾向を直線で\n先に取る"]
    vals = [info["models"]["勾配ブースティング"], info["detrend"]["mae"]]
    biases = [info["bias"], info["detrend"]["bias"]]
    bs = ax.bar(range(2), vals, color=[C.CORAL, C.TEAL], width=0.55)
    for b, v, bi in zip(bs, vals, biases):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.1f}\n（平均 {bi:+.0f}人）", ha="center", fontsize=9.5)
    ax.set_xticks(range(2)); ax.set_xticklabels(names); ax.set_ylim(0, 38)
    ax.set_ylabel("未来の半年の、平均の外れ（人）"); ax.set_title("傾向を先に取ると", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "boost-trend.svg")


# ---------------------------------------------------------------- 002 モデルを説明する
def l002():
    import json

    info = json.loads((ANS / "A01-AIML-002/experiment/explain.json").read_text(encoding="utf-8"))
    plt = mpl_setup()
    names = info["features"]

    # 0. 3つの方法（図解）
    f = Fig(960, 330, "3つの説明の方法：それぞれ、違う質問に答える")
    cols = [(C.TEAL, C.TEAL_L, "シャッフルしたときの重要度", "この列を使えなくすると、\n外れはどれだけ増える？", "1つの列だけ、行の順番を\nシャッフルして、外れを測る", "全体（列ごとに1つの数）"),
            (C.MUSTARD, C.MUSTARD_L, "部分依存・ICE", "この列の値を変えると、\n予測はどう動く？", "全部の行で、1つの列だけを\nある値に置きかえて、予測する", "全体（列ごとに1本の線）"),
            (C.CORAL, C.CORAL_L, "シャープレイ値", "この1日の予測に、\n各列はいくつ寄与した？", "列を入れる順番すべてで、\n入れる前後の差を平均する", "1行ごと（合計が予測になる）")]
    for k, (st, fi, title, q, how, unit) in enumerate(cols):
        x = 30 + k * 310
        f.box(x, 66, 280, 44, title, fill=st, stroke=st, color=C.WHITE, size=14.5)
        f.box(x, 118, 280, 66, q, fill=fi, stroke=st, size=13, weight="normal")
        f.text(x + 10, 210, "やり方", size=11.5, anchor="start", color=C.GRAY_D)
        f.text(x + 140, 232, how, size=12.5)
        f.text(x + 10, 290, "分かる単位", size=11.5, anchor="start", color=C.GRAY_D)
        f.text(x + 140, 312, unit, size=12.5, weight="bold", color=st)
    f.save(OUT / "expl-how.svg", "3つの説明の方法。シャッフルしたときの重要度は、1つの列の行の順番をシャッフルして、外れがどれだけ増えるかを測り、列ごとに1つの数で全体を表す。部分依存とICEは、全部の行で1つの列だけをある値に置きかえて予測し、列ごとに1本の線で表す。シャープレイ値は、列を入れる順番すべてで入れる前後の差を平均し、1行ごとに各列の寄与を出す。寄与の合計は予測になる")

    # 1. 重要度：未来と学習、意味のない列
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    ax = axes[0]
    order = np.argsort(info["perm"]["test"])[::-1]
    yy = np.arange(len(order))
    ax.barh(yy - 0.2, [info["perm"]["test"][i] for i in order], 0.38, xerr=[info["perm"]["test_sd"][i] for i in order], color=C.TEAL, label="未来の半年で測る")
    ax.barh(yy + 0.2, [info["perm"]["train"][i] for i in order], 0.38, color=C.GRAY, edgecolor=C.GRAY_D, label="学習に使ったデータで測る")
    ax.set_yticks(yy); ax.set_yticklabels([names[i] for i in order], fontsize=9.5); ax.invert_yaxis()
    ax.set_xlabel("シャッフルすると、平均の外れが何人増えるか")
    ax.set_title("シャッフルしたときの重要度", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="lower right")
    ax = axes[1]
    nm = names + ["レシートの番号\nの下2桁（意味なし）"]
    sp = np.array(info["noise"]["split"]) * 100
    pt = np.array(info["noise"]["perm_test"])
    yy = np.arange(len(nm))
    ax.barh(yy, sp, color=[C.GRAY] * 8 + [C.CORAL], edgecolor=C.GRAY_D)
    for yv, v, q in zip(yy, sp, pt):
        q = 0.0 if abs(q) < 0.05 else q
        ax.text(v + 0.3, yv, f"{v:.0f}%　（シャッフル：{q:+.1f}人）", va="center", fontsize=8.8, color=C.CORAL if yv == 8 else C.INK)
    ax.set_yticks(yy); ax.set_yticklabels(nm, fontsize=9.5); ax.invert_yaxis()
    ax.set_xlim(0, 30); ax.set_xlabel("木の中で、その列で分けた回数の割合（%）")
    ax.set_title("分けた回数で数えると、意味のない列も重要に見える", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "expl-perm.svg")

    # 2. 部分依存と ICE
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    ax = axes[0]
    pt_ = info["pd_temp"]
    pdv = np.array(pt_["y"])
    true = np.array(info["true_temp"])
    ax.plot(pt_["x"], pdv - pdv.mean(), color=C.TEAL, lw=2.4, label="部分依存（モデルから）")
    ax.plot(pt_["x"], true - true.mean(), color=C.INK, lw=1.4, ls="--", label="本当の関係（データを作った式）")
    ax.set_xlabel("気温（℃）"); ax.set_ylabel("予測の変化（人、平均を0にそろえる）")
    ax.set_title("気温の部分依存：暑いと増え、暑すぎると減る", loc="left", fontsize=10.5)
    ax.legend(fontsize=9)
    ax = axes[1]
    ir = info["ice_rain"]
    rows = np.array(ir["rows"])
    for r, we in zip(rows, ir["weekend"]):
        ax.plot(ir["x"], r - r[0], color=C.MUSTARD if we else C.TEAL, lw=0.9, alpha=0.6)
    pdr = np.array(info["pd_rain"])
    ax.plot(ir["x"], pdr - pdr[0], color=C.INK, lw=2.6, label="部分依存（全部の平均）")
    ax.plot([], [], color=C.MUSTARD, label="週末・祝日の行")
    ax.plot([], [], color=C.TEAL, label="平日の行")
    ax.set_xlabel("雨の量（mm）"); ax.set_ylabel("雨0mmのときからの変化（人）")
    ax.set_title("雨のICE：1行に1本。週末の行ほど、雨で大きく減る", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="lower left")
    fig.tight_layout()
    mpl_save(fig, OUT / "expl-pd.svg")

    # 3. シャープレイ値（2日）
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for ax, (title, dd) in zip(axes, info["days"].items()):
        phi = np.array(dd["phi"])
        order = np.argsort(-np.abs(phi))
        cur = dd["base"]
        ys = []
        for k, j in enumerate(order):
            v = phi[j]
            ax.barh(k, v, left=cur, color=C.TEAL if v > 0 else C.CORAL, height=0.6)
            ax.text(max(cur, cur + v) + 3, k, f"{v:+.0f}", va="center", fontsize=9)
            cur += v
            ys.append(k)
        x = dd["x"]
        labels = []
        for j in order:
            val = x[j]
            fmt_ = {0: lambda v: "月火水木金土日"[int(v)] + "曜", 1: lambda v: f"{int(v)}月", 2: lambda v: "祝日" if v else "祝日でない",
                    3: lambda v: "催しあり" if v else "催しなし", 4: lambda v: f"{v:.1f}℃", 5: lambda v: f"{v:.1f}mm",
                    6: lambda v: f"{v:.0f}人", 7: lambda v: f"{v:.0f}人"}[j](val)
            labels.append(f"{names[j]}：{fmt_}")
        ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=9); ax.invert_yaxis()
        ax.axvline(dd["base"], color=C.GRAY_D, ls=":", lw=1)
        ax.axvline(dd["pred"], color=C.INK, lw=1.2)
        ax.text(dd["base"], len(order) - 0.3, f"基準 {dd['base']:.0f}", ha="center", fontsize=9, color=C.GRAY_D)
        ax.text(dd["pred"], -0.75, f"予測 {dd['pred']:.0f}（実際 {dd['y']:.0f}）", ha="center", fontsize=9.5, weight="bold")
        ax.set_ylim(len(order) - 0.1, -1.1)
        cum = dd["base"] + np.concatenate([[0], np.cumsum(phi[order])])
        ax.set_xlim(cum.min() - 12, cum.max() + 22)
        ax.set_xlabel("来店数")
        ax.set_title(f"{title}（{dd['date']}）", loc="left", fontsize=10.5, pad=18)
    fig.tight_layout()
    mpl_save(fig, OUT / "expl-shap.svg")

    # 4. 落とし穴：ほとんど同じ列・ありえない組み合わせ
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.0))
    ax = axes[0]
    labels_ = ["気温だけ", "気温と、もう1つの温度計"]
    t1 = info["perm"]["test"][4]
    cp = info["copy"]
    ax.bar([0], [t1], color=C.TEAL, width=0.5)
    ax.bar([1], [cp[4]], color=C.TEAL, width=0.5, label="気温")
    ax.bar([1], [cp[8]], bottom=[cp[4]], color=C.MUSTARD, width=0.5, label="もう1つの温度計")
    ax.text(0, t1 + 0.08, f"{t1:.1f}", ha="center", fontsize=10)
    ax.text(1, cp[4] / 2, f"{cp[4]:.1f}", ha="center", color=C.WHITE, fontsize=10)
    ax.text(1, cp[4] + cp[8] / 2, f"{cp[8]:.1f}", ha="center", fontsize=10)
    ax.set_xticks([0, 1]); ax.set_xticklabels(labels_); ax.set_ylim(0, 4.2)
    ax.set_ylabel("シャッフルしたときの重要度（人）")
    ax.set_title("ほとんど同じ列があると、重要度が分かれて小さく見える", loc="left", fontsize=10.5)
    ax.legend(fontsize=9)
    ax = axes[1]
    se = info["pd_temp_season"]
    xs = np.array(info["pd_temp"]["x"])
    for key, col, lab in (("summer", C.CORAL, "7・8月の行だけ"), ("winter", C.TEAL, "12月の行だけ")):
        yv = np.array(se[key])
        lo, hi = se[key + "_range"]
        inside = (xs >= lo) & (xs <= hi)
        ax.plot(xs, yv, color=col, lw=1.2, ls=":")
        ax.plot(xs[inside], yv[inside], color=col, lw=2.6, label=f"{lab}（実際の気温 {lo:.0f}〜{hi:.0f}℃）")
    ax.set_xlabel("気温（℃）"); ax.set_ylabel("予測の平均（人）")
    ax.set_title("点線は、実際にはありえない組み合わせ（12月に35℃）の予測", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "expl-traps.svg")


# ---------------------------------------------------------------- 003 ニューラルネット
def l003():
    mlp = mod(ANS / "A01-AIML-003/mlp.py", "mlp")
    X, y = mlp.load(WS / "03-neural-net/data/customers.csv")
    plt = mpl_setup()
    snaps = {}
    params, hist = mlp.train(X, y, every=1, callback=lambda s, p: snaps.__setitem__(s, {k: v.copy() for k, v in p.items()})
                             if s in (0, 50, 300, 2000) else None)
    gx, gy = np.meshgrid(np.linspace(-2.2, 2.2, 160), np.linspace(-2.2, 2.2, 160))
    grid = np.c_[gx.ravel(), gy.ravel()]

    def scatter(ax):
        ax.scatter(X[y == 1, 0], X[y == 1, 1], s=10, color=C.TEAL, edgecolor="white", linewidth=0.3, label="リピートした")
        ax.scatter(X[y == 0, 0], X[y == 0, 1], s=10, color=C.CORAL, marker="x", linewidth=0.8, label="しなかった")

    fig, axes = plt.subplots(1, 4, figsize=(12, 3.3), sharey=True)
    for ax, step in zip(axes, (0, 50, 300, 2000)):
        p, _ = mlp.forward(snaps[step], grid)
        ax.contourf(gx, gy, p.reshape(gx.shape), levels=np.linspace(0, 1, 11), cmap="BrBG", alpha=0.35)
        ax.contour(gx, gy, p.reshape(gx.shape), levels=[0.5], colors=C.INK, linewidths=1.6)
        scatter(ax)
        acc = mlp.accuracy(snaps[step], X, y)
        ax.set_title(f"{step}回目\n損失 {hist[step]:.2f}・正解率 {acc:.0%}", fontsize=10.5, loc="left")
        ax.set_xlabel("来店回数（そろえた値）")
        ax.grid(False)
    axes[0].set_ylabel("最後の来店からの日数（そろえた値）")
    from matplotlib.lines import Line2D

    handles, labels = axes[0].get_legend_handles_labels()
    handles.append(Line2D([], [], color=C.INK, lw=1.6))
    labels.append("境界（確率0.5）")
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.04), fontsize=10)
    mpl_save(fig, OUT / "nn-boundary.svg")

    # 損失の曲線と、直線だけのモデルとの比較
    w = np.zeros(2); b = 0.0
    for _ in range(3000):
        p = 1 / (1 + np.exp(-(X @ w + b)))
        w -= 0.5 * X.T @ (p - y) / len(y); b -= 0.5 * np.mean(p - y)
    lin_acc = float(np.mean(((1 / (1 + np.exp(-(X @ w + b)))) >= 0.5) == (y == 1)))
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.4))
    axes[0].plot(hist, color=C.TEAL, lw=1.8)
    axes[0].set_xlabel("学習の回数（ステップ）")
    axes[0].set_ylabel("損失（交差エントロピー）")
    axes[0].set_title("損失は少しずつ下がる", loc="left", fontsize=11)
    pl = 1 / (1 + np.exp(-(grid @ w + b)))
    axes[1].contourf(gx, gy, pl.reshape(gx.shape), levels=np.linspace(0, 1, 11), cmap="BrBG", alpha=0.35)
    axes[1].contour(gx, gy, pl.reshape(gx.shape), levels=[0.5], colors=C.INK, linewidths=1.6)
    scatter(axes[1])
    axes[1].set_title(f"隠れ層なし（直線で分けるだけ）：正解率 {lin_acc:.0%}", loc="left", fontsize=11)
    axes[1].grid(False)
    mpl_save(fig, OUT / "nn-loss-linear.svg")

    # 隠れ層の1つ1つが見ているもの
    _, cache = mlp.forward(params, grid)
    h = cache["h"]
    w2 = params["W2"][:, 0]
    fig, axes = plt.subplots(2, 4, figsize=(11, 5.2), sharex=True, sharey=True)
    for i, ax in enumerate(axes.ravel()):
        ax.contourf(gx, gy, h[:, i].reshape(gx.shape), levels=np.linspace(-1, 1, 11), cmap="PuOr", alpha=0.75)
        ax.set_title(f"ニューロン{i + 1}（出力への重み {w2[i]:+.1f}）", fontsize=9.5, loc="left")
        ax.grid(False)
        ax.set_xticks([]); ax.set_yticks([])
    mpl_save(fig, OUT / "nn-hidden.svg")
    print("003:", f"loss {hist[0]:.3f}->{hist[-1]:.3f}", "acc", mlp.accuracy(params, X, y), "linear", lin_acc,
          {s: round(hist[s], 3) for s in (0, 50, 300, 2000)}, {s: mlp.accuracy(snaps[s], X, y) for s in (0, 50, 300, 2000)})

    # 学習率を変えると
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    lr_res = {}
    for lr, color in [(0.05, C.MUSTARD), (0.5, C.TEAL), (5.0, C.CORAL), (30.0, C.INK)]:
        _, hh = mlp.train(X, y, lr=lr)
        lr_res[lr] = (round(hh[-1], 3), round(max(hh), 2))
        ax.plot(hh, color=color, lw=1.6, label=f"学習率 {lr}")
    ax.set_ylim(0, 1.6)
    ax.set_xlabel("学習の回数（ステップ）")
    ax.set_ylabel("損失")
    ax.legend(ncol=4, loc="upper right", fontsize=10)
    ax.set_title("学習率（1回に動かす大きさ）を変えると", loc="left", fontsize=11)
    mpl_save(fig, OUT / "nn-lr.svg")
    print("lr:", lr_res)

    # 構造の図
    f = Fig(860, 430, "2層のニューラルネット（2 → 8 → 1）")
    ins = [("来店回数", 160), ("最後の来店からの日数", 280)]
    hy = [80 + i * 40 for i in range(8)]
    for yy in hy:
        for _, iy in ins:
            f.line(222, iy, 415, yy, color=C.GRAY_D, sw=0.8)
        f.line(445, yy, 676, 220, color=C.GRAY_D, sw=0.8)
    for name, yy in ins:
        f.circle(200, yy, 22, fill=C.TEAL_L, stroke=C.TEAL)
        f.text(200, yy - 32, name, size=12.5)
    for yy in hy:
        f.circle(430, yy, 15, fill=C.WHITE, stroke=C.INK)
        f.text(430, yy + 4, "tanh", size=8.5)
    f.circle(700, 220, 24, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(700, 225, "σ", size=15, weight="bold")
    f.text(735, 215, "リピートする", size=12.5, anchor="start")
    f.text(735, 233, "確率 p", size=12.5, anchor="start")
    f.text(200, 405, "入力（2つ）", size=13, weight="bold")
    f.text(430, 405, "隠れ層（8つ）", size=13, weight="bold")
    f.text(700, 405, "出力（1つ）", size=13, weight="bold")
    f.text(315, 68, "W1（2×8）, b1", size=12, color=C.TEAL, mono=True)
    f.text(565, 68, "W2（8×1）, b2", size=12, color=C.TEAL, mono=True)
    f.save(OUT / "nn-structure.svg", "2層のニューラルネットの構造。2つの入力が8つの隠れ層のニューロン（tanh）すべてにつながり、それが1つの出力（シグモイド）につながる")

    # 1つのニューロン
    f = Fig(860, 250, "1つのニューロンがすること：かけて、足して、曲げる")
    f.box(30, 70, 150, 44, "来店回数 x₁ = 1.2", size=12.5, weight="normal")
    f.box(30, 140, 150, 44, "日数 x₂ = −0.5", size=12.5, weight="normal")
    f.arrow(180, 92, 300, 120, label="× w₁ = 0.8", label_dy=-8)
    f.arrow(180, 162, 300, 140, label="× w₂ = −1.5", label_dy=22)
    f.box(300, 95, 170, 70, "足す ＋ b", sub="0.96 ＋ 0.75 ＋ 0.1\n＝ z = 1.81", fill=C.TEAL_L, stroke=C.TEAL)
    f.arrow(470, 130, 560, 130)
    f.box(560, 95, 130, 70, "tanh で曲げる", sub="tanh(1.81) ≈ 0.95", fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.arrow(690, 130, 760, 130)
    f.text(800, 125, "0.95", size=16, weight="bold")
    f.text(800, 145, "次の層へ", size=11, color=C.GRAY_D)
    f.text(430, 222, "曲げないと、何層重ねても「直線で分ける」ことしかできない", size=12.5, color=C.CORAL)
    f.save(OUT / "nn-neuron.svg", "1つのニューロンの計算。入力に重みをかけて足し、かたよりを足してから、tanhで曲げた値を次の層へ渡す")

    # 逆伝播
    f = Fig(860, 300, "誤差逆伝播：出力の「ずれ」を、後ろから前へ配る")
    xs = [80, 270, 460, 650]
    labels = [("X", "入力"), ("h = tanh(XW1+b1)", "隠れ層"), ("p = σ(hW2+b2)", "確率"), ("損失 L", "ずれの大きさ")]
    for x, (a, b) in zip(xs, labels):
        f.box(x, 70, 160, 60, a, sub=b, mono=True, size=13)
    for i in range(3):
        f.arrow(xs[i] + 160, 92, xs[i + 1], 92, color=C.TEAL)
    f.text(430, 58, "→ 順伝播（入力から損失まで計算する）", size=12.5, color=C.TEAL, weight="bold")
    back = ["dW1 = Xᵀ·dz1", "dz1 = dh·(1−h²)\ndh = dz2·W2ᵀ", "dz2 = (p − y) / N\ndW2 = hᵀ·dz2"]
    for i in range(3):
        f.arrow(xs[i + 1], 118, xs[i] + 160, 118, color=C.CORAL)
    f.text(430, 158, "← 逆伝播（損失から前へ、勾配を配る）", size=12.5, color=C.CORAL, weight="bold")
    for x, t in zip(xs[:3], back):
        f.box(x, 176, 160, 64, t, fill=C.CORAL_L, stroke=C.CORAL, size=11.5, mono=True, weight="normal")
    f.text(430, 276, "連鎖律：後ろの勾配 × その場の微分 を、前へ前へとかけていく", size=13, weight="bold")
    f.save(OUT / "nn-backprop.svg", "誤差逆伝播の流れ。順伝播で入力から損失まで計算し、逆伝播で損失から入力側へ、勾配を連鎖律でかけながら戻す")


# ---------------------------------------------------------------- 004 自動微分
def fmt(v: float, d: int = 3) -> str:
    t = f"{v:.{d}f}".rstrip("0").rstrip(".")
    return t.replace("-", "−")


def l004():
    import json

    ad = mod(ANS / "A01-AIML-004/autodiff.py", "autodiff")
    V = ad.Value
    plt = mpl_setup()

    # 計算グラフ（値と勾配は、実際に Value で計算した結果）
    x1, w1, x2, w2, b = V(1.2), V(0.8), V(-0.5), V(-1.5), V(0.1)
    m1 = x1 * w1
    m2 = x2 * w2
    s_ = m1 + m2
    z = s_ + b
    h = z.tanh()
    d = h - 0.2
    L = d * d
    L.backward()
    print("004 graph:", {k: (round(v.data, 4), round(v.grad, 4)) for k, v in
                         dict(x1=x1, w1=w1, x2=x2, w2=w2, b=b, m1=m1, m2=m2, s=s_, z=z, h=h, d=d, L=L).items()})
    f = Fig(960, 590, "計算グラフ：1つのニューロンと、2乗の誤差")
    W, H = 128, 66

    def node(x, y, title, v, leaf=False):
        f.rect(x, y, W, H, fill=C.GRAY if leaf else C.WHITE, stroke=C.INK, rx=10 if not leaf else 4)
        f.text(x + W / 2, y + 20, title, size=12.5, weight="bold")
        f.text(x + W / 2, y + 39, f"値 {fmt(v.data)}", size=12.5, color=C.TEAL, weight="bold")
        f.text(x + W / 2, y + 57, f"勾配 {fmt(v.grad)}", size=12.5, color=C.CORAL, weight="bold")
        return (x, y)

    pos = {}
    pos["x1"] = node(30, 90, "x1（入力）", x1, True)
    pos["w1"] = node(175, 90, "w1（重み）", w1, True)
    pos["x2"] = node(340, 90, "x2（入力）", x2, True)
    pos["w2"] = node(485, 90, "w2（重み）", w2, True)
    pos["m1"] = node(102, 215, "m1 = x1 × w1", m1)
    pos["m2"] = node(412, 215, "m2 = x2 × w2", m2)
    pos["b"] = node(640, 215, "b（かたより）", b, True)
    pos["s"] = node(257, 340, "s = m1 + m2", s_)
    pos["z"] = node(257, 480, "z = s + b", z)
    pos["h"] = node(445, 480, "h = tanh(z)", h)
    pos["d"] = node(630, 480, "d = h − 0.2", d)
    pos["L"] = node(812, 480, "L = d × d", L)

    def down(a, b_, dx=0):
        ax, ay = pos[a]
        bx, by = pos[b_]
        f.arrow(ax + W / 2, ay + H, bx + W / 2 + dx, by, color=C.GRAY_D, sw=1.5)

    down("x1", "m1", -20); down("w1", "m1", 20); down("x2", "m2", -20); down("w2", "m2", 20)
    down("m1", "s", -20); down("m2", "s", 20); down("s", "z")
    bx, by = pos["b"]
    f.arrow(bx + W / 2, by + H, pos["z"][0] + W - 10, pos["z"][1], color=C.GRAY_D, sw=1.5)
    for a, b_ in [("z", "h"), ("h", "d")]:
        f.arrow(pos[a][0] + W, pos[a][1] + H / 2, pos[b_][0], pos[b_][1] + H / 2, color=C.GRAY_D, sw=1.5)
    dx_, dy_ = pos["d"]
    lx, ly = pos["L"]
    f.curve(dx_ + W, dy_ + 18, lx, ly + 18, bend=-14, color=C.MUSTARD, sw=2)
    f.curve(dx_ + W, dy_ + H - 18, lx, ly + H - 18, bend=14, color=C.MUSTARD, sw=2)
    f.text(dx_ + W + 30, dy_ - 14, "d を2回使う", size=12, color=C.MUSTARD, weight="bold", anchor="start")
    f.text(dx_ + W / 2, dy_ + H + 22, "勾配は2本の道の合計", size=12, color=C.MUSTARD, weight="bold")
    f.text(dx_ + W / 2, dy_ + H + 40, f"{fmt(d.data)} + {fmt(d.data)} ＝ {fmt(d.grad)}", size=12, color=C.MUSTARD, weight="bold")
    f.text(700, 70, "値：上から順に計算する（順伝播）", size=13, color=C.TEAL, weight="bold", anchor="start")
    f.text(700, 92, "勾配：L から逆向きに計算する（逆伝播）", size=13, color=C.CORAL, weight="bold", anchor="start")
    f.text(700, 114, "灰色の箱：学習で動かす数や、入力", size=12, color=C.GRAY_D, anchor="start")
    f.save(OUT / "ad-graph.svg", "1つのニューロンの計算グラフ。入力と重みのかけ算、足し算、tanh、引き算、2乗を順につなぎ、各節に値と勾配を書いている。dは2回使われ、勾配が足し合わされる")

    # 連鎖律：道ごとにかけて、合流で足す
    x = V(3); a = x + 1; bb = 2 * x; LL = a * bb; LL.backward()
    f = Fig(880, 360, "連鎖律：道ごとに「かけ」て、合流したら「足す」")
    f.box(40, 140, 120, 60, f"x = {fmt(x.data)}", fill=C.GRAY)
    f.box(340, 60, 140, 60, f"a = x + 1 = {fmt(a.data)}", size=13)
    f.box(340, 220, 140, 60, f"b = 2x = {fmt(bb.data)}", size=13)
    f.box(660, 140, 160, 60, f"L = a × b = {fmt(LL.data)}", size=13)
    f.arrow(160, 160, 340, 95, color=C.TEAL)
    f.arrow(160, 180, 340, 245, color=C.CORAL)
    f.arrow(480, 95, 660, 160, color=C.TEAL)
    f.arrow(480, 245, 660, 180, color=C.CORAL)
    f.text(225, 104, "∂a/∂x = 1", size=13, color=C.TEAL, weight="bold")
    f.text(225, 250, "∂b/∂x = 2", size=13, color=C.CORAL, weight="bold")
    f.text(600, 104, "∂L/∂a = b = 6", size=13, color=C.TEAL, weight="bold")
    f.text(600, 250, "∂L/∂b = a = 4", size=13, color=C.CORAL, weight="bold")
    f.text(250, 318, "上の道：6 × 1 ＝ 6", size=14, color=C.TEAL, weight="bold")
    f.text(470, 318, "下の道：4 × 2 ＝ 8", size=14, color=C.CORAL, weight="bold")
    f.text(700, 318, f"x の勾配：6 ＋ 8 ＝ {fmt(x.grad)}", size=15, weight="bold")
    f.text(440, 346, "確かめ：L ＝ 2x² ＋ 2x を微分すると 4x ＋ 2。x ＝ 3 のとき 14", size=12, color=C.GRAY_D)
    f.save(OUT / "ad-chain.svg", "連鎖律の図。xからaとbの2本の道を通ってLへ行く。道ごとに局所的な微分をかけ、6と8を足して、xの勾配は14になる")

    # 順番の大切さ
    def run(order_names):
        x = V(1); m = x + 1; p = 3 * m; q = m * m; L = p + q
        nodes = {"L": L, "p": p, "q": q, "m": m, "x": x}
        L.grad = 1.0
        for n in order_names:
            nodes[n]._backward()
        return x.grad, m.grad

    good, bad = run(["L", "p", "q", "m", "x"]), run(["L", "p", "m", "q", "x"])
    print("004 order:", good, bad)
    f = Fig(940, 400, "勾配を配る順番：子の勾配が全部そろってから、親へ配る")
    for k, (ox, title, order, res, ok) in enumerate([
        (20, "正しい順（トポロジカル順の逆）", ["L", "p", "q", "m", "x"], good, True),
        (480, "まちがった順", ["L", "p", "m", "q", "x"], bad, False),
    ]):
        col = C.TEAL if ok else C.CORAL
        f.text(ox + 220, 70, title, size=14.5, weight="bold", color=col)
        P = {"x": (ox + 20, 170), "m": (ox + 120, 170), "p": (ox + 240, 110), "q": (ox + 240, 230), "L": (ox + 360, 170)}
        lab = {"x": "x = 1", "m": "m = x+1", "p": "p = 3m", "q": "q = m×m", "L": "L = p+q"}
        for a_, b_ in [("x", "m"), ("m", "p"), ("m", "q"), ("p", "L"), ("q", "L")]:
            (ax, ay), (bx2, by2) = P[a_], P[b_]
            f.arrow(ax + 70, ay + 18, bx2, by2 + 18, color=C.GRAY_D, sw=1.4)
        for n_, (px, py) in P.items():
            f.box(px, py, 70, 36, lab[n_], size=11.5, weight="normal")
            i = order.index(n_) + 1
            f.circle(px + 64, py, 11, fill=col, stroke=col)
            f.text(px + 64, py + 4.5, str(i), size=11.5, color=C.WHITE, weight="bold")
        f.text(ox + 220, 300, "配る順：" + " → ".join(order), size=13, mono=True)
        f.text(ox + 220, 330, f"x の勾配 ＝ {fmt(res[0])}" + ("（正しい）" if ok else "（正しくは7）"), size=14, weight="bold", color=col)
        f.text(ox + 220, 356, "m は p と q の両方から受け取ってから配る" if ok else "m が q の分（4）を受け取る前に配ってしまう",
               size=12, color=C.GRAY_D)
    f.line(470, 60, 470, 370, color=C.GRAY, sw=1.2, dash="4 4")
    f.save(OUT / "ad-order.svg", "勾配を配る順番の比較。正しい順ではmがpとqの両方から勾配を受け取ってからxへ配り、xの勾配は7。まちがった順では、mがqの分を受け取る前に配り、xの勾配が3になる")

    # 速さ（実験の結果）
    info = json.loads((ANS / "A01-AIML-004/experiment/speed.json").read_text())
    rows = info["rows"]
    n = [r["n"] for r in rows]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    ax = axes[0]
    ax.plot(n, [r["auto_s"] * 1000 for r in rows], "o-", color=C.CORAL, lw=1.8, label="自動微分（Value）")
    ax.plot(n, [r["auto_nogc_s"] * 1000 for r in rows], "o--", color=C.MUSTARD, lw=1.6, label="自動微分（GCを止めた）")
    ax.plot(n, [r["numpy_s"] * 1000 for r in rows], "o-", color=C.TEAL, lw=1.8, label="NumPyで手書きした逆伝播")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.minorticks_off()
    ax.set_xticks(n); ax.set_xticklabels([str(v) for v in n])
    ax.set_xlabel("会員の数 N")
    ax.set_ylabel("勾配を1回求める時間（ミリ秒、対数）")
    r4 = rows[-1]
    ax.annotate(f"約{r4['auto_s'] / r4['numpy_s']:,.0f}倍", xy=(400, (r4["auto_s"] * r4["numpy_s"]) ** 0.5 * 1000), xytext=(130, 0.25),
                fontsize=11, color=C.INK, arrowprops=dict(arrowstyle="-", color=C.GRAY_D))
    ax.legend(fontsize=9.5, loc="upper left")
    ax.set_title("中央値（N=400のとき、計算グラフの節は32,836個）", loc="left", fontsize=10.5)
    ax = axes[1]
    rep = info["repeat400"]
    runs = range(1, 16)
    ax.plot(runs, [t * 1000 for t in rep["normal"]["times"]], "o-", color=C.CORAL, lw=1.6, label="そのまま")
    ax.plot(runs, [t * 1000 for t in rep["free"]["times"]], "s-", color=C.TEAL, lw=1.6, label="使い終わったグラフを切る")
    ax.set_ylim(0, None)
    ax.set_xlabel("何回目の計算か（N=400で15回くり返す）")
    ax.set_ylabel("時間（ミリ秒）")
    gn, gf = rep["normal"], rep["free"]
    ax.set_title(f"GCの時間：{gn['gc_s']:.2f}秒 → {gf['gc_s']:.2f}秒（合計 {gn['sum_s']:.2f}秒 → {gf['sum_s']:.2f}秒）",
                 loc="left", fontsize=10.5)
    ax.legend(fontsize=9.5, loc="upper right")
    mpl_save(fig, OUT / "ad-speed.svg")
    print("004 speed:", [(r["n"], round(r["numpy_s"] * 1e6, 1), round(r["auto_s"] * 1e3, 2), round(r["auto_nogc_s"] * 1e3, 2), r["nodes"]) for r in rows],
          {k: (round(statistics_median(v["times"]) * 1e3, 1), v["by_generation"], round(v["gc_s"], 3), round(v["sum_s"], 3)) for k, v in rep.items()})


def statistics_median(xs):
    import statistics
    return statistics.median(xs)


# ---------------------------------------------------------------- 005 トークナイザ
def token_row(f, x0, y, pieces, max_w, h=30, size=13):
    """トークンを色つきの箱で並べる。読めないバイトは灰色の小さな文字。返り値は次の行の y。"""
    fills = [C.TEAL_L, C.MUSTARD_L, C.CORAL_L]
    strokes = [C.TEAL, C.MUSTARD, C.CORAL]
    x = x0
    for i, p in enumerate(pieces):
        raw = p.startswith("<") and p.endswith(">") and len(p) > 2
        label = p[1:-1] if raw else p
        fs = 10.5 if raw else size
        w = max(22, f.width_of(label, fs) + 12)
        if x + w > x0 + max_w:
            x = x0
            y += h + 8
        f.rect(x, y, w, h, fill=C.GRAY if raw else fills[i % 3], stroke=C.GRAY_D if raw else strokes[i % 3], rx=5, sw=1.2)
        f.text(x + w / 2, y + h / 2 + fs * 0.36, label, size=fs, mono=raw, color=C.INK)
        x += w + 4
    return y + h


def l005():
    import json

    bpe = mod(ANS / "A01-AIML-005/bpe.py", "bpe")
    tokviz = mod(ANS / "A01-AIML-005/tokviz.py", "tokviz")
    info = json.loads((ANS / "A01-AIML-005/experiment/tok.json").read_text())
    plt = mpl_setup()

    # UTF-8 のバイト
    f = Fig(900, 300, "文字を UTF-8 のバイト（0〜255の数）にする")
    x = 40
    for ch in "こもれび珈琲":
        bs = ch.encode()
        f.text(x + 66, 78, ch, size=22, weight="bold")
        for k, b in enumerate(bs):
            f.rect(x + k * 44, 92, 42, 32, fill=C.TEAL_L, stroke=C.TEAL, rx=4, sw=1.2)
            f.text(x + k * 44 + 21, 113, f"{b:02x}", size=12, mono=True)
        x += 138
    f.text(450, 150, "日本語の多くの文字は、1文字が3バイト。6文字で18バイト", size=13, color=C.TEAL, weight="bold")
    x = 200
    for ch in "Komorebi":
        f.text(x + 21, 198, ch, size=20, weight="bold")
        f.rect(x, 210, 42, 32, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=4, sw=1.2)
        f.text(x + 21, 231, f"{ord(ch):02x}", size=12, mono=True)
        x += 62
    f.text(450, 272, "英字は1文字が1バイト。8文字で8バイト", size=13, color=C.MUSTARD, weight="bold")
    f.save(OUT / "tok-utf8.svg", "UTF-8のバイトの図。こもれび珈琲の6文字は、1文字3バイトで18バイト。Komorebiの8文字は、1文字1バイトで8バイト")

    # まとめていく様子（実際の学習の順番）
    train = (WS / "05-tokenizer/data/train.txt").read_text(encoding="utf-8")
    full = bpe.BPE()
    full.train(train, 256 + 4000)

    def trunc(m):
        t = bpe.BPE()
        for pair, nid in full.merges.items():
            if nid < 256 + m:
                t.merges[pair] = nid
                t.vocab[nid] = full.vocab[nid]
        return t

    word = "こもれびの"
    rows = [(0, "学習前"), (1, "1回目：e3 と 81 をまとめる"), (2, "2回目：e3 と 82 をまとめる"),
            (6, "6回目まで：「の」が1つのトークンに"), (1000, "1000回目まで")]
    f = Fig(900, 70 + 62 * len(rows) + 20, "BPE：いちばん多く隣り合う組を、1つにまとめていく（実際の学習の順番）")
    y = 64
    for m, label in rows:
        ps = tokviz.pieces(trunc(m), word)
        f.text(30, y + 20, label, size=12.5, anchor="start", weight="bold")
        token_row(f, 330, y, ps, 540)
        f.text(880, y + 20, f"{len(ps)}個", size=12.5, anchor="end", color=C.GRAY_D)
        y += 62
    f.save(OUT / "tok-merge.svg", "BPEの学習の様子。「こもれびの」は学習前は15バイト。1回目にe3と81、2回目にe3と82がまとまり、6回目までに「の」が1つになる。1000回目までに、さらに少なくなる")
    print("005 merge rows:", {m: tokviz.pieces(trunc(m), word) for m, _ in rows})

    # 文の切れ目
    sent = "こもれび珈琲の朝のピークは、1秒に8件の注文が来ます。"
    f = Fig(940, 520, "同じ文の切れ目：語彙を増やすと、トークンは少なく長くなる")
    y = 62
    for m in [0, 200, 1000, 4000]:
        ps = tokviz.pieces(trunc(m), sent)
        f.text(30, y + 20, f"{m}回まとめた", size=13, anchor="start", weight="bold")
        f.text(30, y + 40, f"{len(ps)}トークン", size=12, anchor="start", color=C.GRAY_D)
        y = token_row(f, 160, y, ps, 760) + 22
    f.text(470, y + 6, "灰色：文字の途中で切れていて、1つでは読めないトークン（中身のバイトを16進数で表示）", size=12, color=C.GRAY_D)
    f.set_height(int(y + 30))
    f.save(OUT / "tok-pieces.svg", "同じ文を、まとめた回数が0、200、1000、4000のトークナイザで切った結果。0回は77個のバイト、4000回はこもれび・珈琲・注文などのまとまりで20個")

    # 語彙の大きさと、1トークンあたりの文字数
    sw = info["sweep"]
    m = [r["merges"] for r in sw]
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    ax.plot(m, [r["train"]["chars_per_token"] for r in sw], "o-", color=C.TEAL, lw=1.8, label="学習に使った文章")
    ax.plot(m, [r["test"]["chars_per_token"] for r in sw], "s--", color=C.CORAL, lw=1.8, label="学習に使っていない文章（中級17章）")
    ax.axhline(1, color=C.GRAY_D, lw=1, ls=":")
    ax.text(4000, 1.02, "1トークン＝1文字", ha="right", va="bottom", fontsize=9.5, color=C.GRAY_D)
    ax.set_xlabel("まとめた回数（語彙の数 − 256）")
    ax.set_ylabel("1トークンあたりの文字数")
    ax.legend(loc="lower right", fontsize=10)
    ax.set_title("語彙を増やすと1トークンが長くなるが、伸びはだんだん小さくなる", loc="left", fontsize=11)
    mpl_save(fig, OUT / "tok-vocab.svg")

    # 言語とトークナイザ
    lang = info["lang"]
    names = [("ja", "日本語で学習"), ("mix", "英語9割・日本語1割で学習"), ("en", "英語だけで学習")]
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    xs = np.arange(len(names))
    ja = [lang[k]["ja_tokens"] for k, _ in names]
    en = [lang[k]["en_tokens"] for k, _ in names]
    b1 = ax.bar(xs - 0.18, ja, 0.34, color=C.TEAL, label="日本語の12文")
    b2 = ax.bar(xs + 0.18, en, 0.34, color=C.MUSTARD, label="同じ意味の英語の12文")
    for bars in (b1, b2):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 10, f"{int(r.get_height())}", ha="center", fontsize=10)
    ax.set_xticks(xs)
    ax.set_xticklabels([n for _, n in names])
    ax.set_ylabel("トークン数")
    ax.set_ylim(0, max(ja + en) * 1.15)
    ax.legend(loc="upper left", fontsize=10)
    ax.set_title(f"トークナイザ（語彙1256）で切ったトークン数。日本語12文は{lang['ja_bytes']}バイト", loc="left", fontsize=11)
    ax.grid(axis="x", visible=False)
    mpl_save(fig, OUT / "tok-lang.svg")


# ---------------------------------------------------------------- 006 埋め込み
CAT_COLORS = {"ホットコーヒー": "#8b5a2b", "アイスドリンク": "#3b8ea5", "紅茶": "#c0392b", "朝食": "#f2b134",
              "昼食": "#1f6f78", "スイーツ": "#e07a5f", "子ども": "#7aa95c", "物販": "#6c5b7b"}


def spread_labels(xy, iters=300, min_d=0.09):
    """ラベルの位置を、重ならないように少しずつ押し広げる（点からは離れすぎないようにする）。"""
    pos = xy.copy()
    for _ in range(iters):
        moved = False
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                d = pos[i] - pos[j]
                dist = np.hypot(d[0], d[1] * 2.2)
                if dist < min_d:
                    push = (d / (dist + 1e-9)) * (min_d - dist) / 2
                    pos[i] += push
                    pos[j] -= push
                    moved = True
        pos += (xy - pos) * 0.02
        if not moved:
            break
    return pos


def l006():
    import json

    info = json.loads((ANS / "A01-AIML-006/experiment/embed.json").read_text())
    items, cat = info["items"], info["category"]
    E = np.array(info["W_in"])
    N = E / np.linalg.norm(E, axis=1, keepdims=True)
    plt = mpl_setup()

    # 2次元に写した地図（主成分分析）
    Z = N - N.mean(axis=0)
    _, sv, Vt = np.linalg.svd(Z, full_matrices=False)
    P = Z @ Vt[:2].T
    P = (P - P.min(axis=0)) / (P.max(axis=0) - P.min(axis=0))
    fig, ax = plt.subplots(figsize=(9.6, 6.2))
    for c, col in CAT_COLORS.items():
        idx = [i for i, x in enumerate(items) if cat[x] == c]
        ax.scatter(P[idx, 0], P[idx, 1], s=46, color=col, label=c, edgecolor="white", linewidth=0.6, zorder=3)
    center = P.mean(axis=0)
    for c, col in CAT_COLORS.items():
        idx = [i for i, x in enumerate(items) if cat[x] == c]
        cxy = P[idx].mean(axis=0)
        d = cxy - center
        d = d / (np.linalg.norm(d) + 1e-9)
        tx, ty = cxy + d * np.array([0.13, 0.10])
        ha = "left" if d[0] > 0.3 else ("right" if d[0] < -0.3 else "center")
        manual = {"朝食": (0.2, 0.04, "left"), "子ども": (0.17, 0.13, "left"), "紅茶": (-0.13, -0.15, "right"),
                  "物販": (-0.16, 0.0, "right")}
        if c in manual:
            dx, dy, ha = manual[c]
            tx, ty = cxy[0] + dx, cxy[1] + dy
        text = c + "\n" + "\n".join(items[i] for i in idx)
        ax.annotate(text, xy=cxy, xytext=(tx, ty), fontsize=9, color=col, ha=ha, va="center", linespacing=1.25,
                    arrowprops=dict(arrowstyle="-", color=C.GRAY_D, lw=0.7), zorder=4)
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_xlim(-0.32, 1.32); ax.set_ylim(-0.3, 1.3)
    ax.set_title("学習した16次元の埋め込みを、2次元に写した地図（主成分分析）", loc="left", fontsize=11)
    ax.grid(False)
    mpl_save(fig, OUT / "emb-map.svg")
    print("006 svd share:", (sv[:2] ** 2).sum() / (sv ** 2).sum())

    # コサイン類似度の表
    order = [items.index(x) for x in info["menu_order"]]
    S = (N @ N.T)[np.ix_(order, order)]
    names = [items[i] for i in order]
    fig, ax = plt.subplots(figsize=(8.4, 7.4))
    im = ax.imshow(S, cmap="BrBG", vmin=-1, vmax=1)
    ax.set_xticks(range(len(names))); ax.set_xticklabels(names, rotation=90, fontsize=7.5)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=7.5)
    b = 0
    for c in CAT_COLORS:
        n = sum(1 for x in names if cat[x] == c)
        ax.add_patch(__import__("matplotlib").patches.Rectangle((b - 0.5, b - 0.5), n, n, fill=False, ec=C.INK, lw=1.2))
        b += n
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, label="コサイン類似度")
    ax.set_title("すべての組のコサイン類似度（黒い枠＝同じ種類）", loc="left", fontsize=11)
    ax.grid(False)
    mpl_save(fig, OUT / "emb-heat.svg")

    # 次元と学習率
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.7))
    dims = sorted(int(k) for k in info["dims"])
    vals = [info["dims"][str(d)] for d in dims]
    mean = [np.mean(v) for v in vals]
    axes[0].errorbar(dims, mean, yerr=[[m - min(v) for m, v in zip(mean, vals)], [max(v) - m for m, v in zip(mean, vals)]],
                     fmt="o-", color=C.TEAL, capsize=4, lw=1.8)
    axes[0].set_xscale("log", base=2); axes[0].minorticks_off()
    axes[0].set_xticks(dims); axes[0].set_xticklabels([str(d) for d in dims])
    axes[0].set_ylim(0, 1.05)
    axes[0].set_xlabel("埋め込みの次元")
    axes[0].set_ylabel("似ている上位2つが同じ種類の割合")
    axes[0].set_title("次元を変える（3回学習した平均と、最小・最大）", loc="left", fontsize=10.5)
    for lr, col in [("0.1", C.MUSTARD), ("1.0", C.TEAL), ("5.0", C.CORAL)]:
        axes[1].plot(range(1, 11), info["lrs"][lr], "o-", color=col, lw=1.6, ms=4, label=f"学習率 {lr}")
    axes[1].text(10, 3.9, "学習率20：1回目で発散（nan）", ha="right", fontsize=10, color=C.INK)
    axes[1].set_xlabel("学習した回数（全部の組を1回ずつ使って1回）")
    axes[1].set_ylabel("損失")
    axes[1].legend(fontsize=9.5)
    axes[1].set_title("学習率を変える", loc="left", fontsize=10.5)
    mpl_save(fig, OUT / "emb-dim.svg")

    # ネガティブサンプリングの考え方
    f = Fig(900, 330, "学び方：本物の組は近づけ、でたらめな組は遠ざける")
    f.box(330, 120, 200, 70, "ブレンド", sub="W_in の行（自分を表す）", fill=C.TEAL_L, stroke=C.TEAL, size=16)
    f.box(40, 70, 180, 56, "トースト", sub="同じ注文に入っていた", fill=C.WHITE, size=14)
    f.box(640, 60, 220, 56, "キッズプレート", sub="でたらめに選んだ", fill=C.GRAY, size=14)
    f.box(640, 190, 220, 56, "マグカップ", sub="でたらめに選んだ", fill=C.GRAY, size=14)
    f.arrow(220, 98, 330, 140, color=C.TEAL, sw=2.2, both=True)
    f.text(250, 160, "内積を大きく", size=13, color=C.TEAL, weight="bold")
    f.text(250, 178, "σ(v·u) → 1", size=12, color=C.TEAL, mono=True)
    f.arrow(530, 140, 640, 90, color=C.CORAL, sw=2.2, dash="6 4")
    f.arrow(530, 170, 640, 218, color=C.CORAL, sw=2.2, dash="6 4")
    f.text(585, 160, "小さく", size=13, color=C.CORAL, weight="bold")
    f.text(450, 270, "相手の側は W_out の行（周りに来たときの顔）。損失 ＝ −log σ(v·u) − Σ log σ(−v·u_でたらめ)", size=12.5)
    f.text(450, 298, "でたらめな相手は、よく出る商品ほど選ばれやすくする（回数の0.75乗に比例）", size=12, color=C.GRAY_D)
    f.save(OUT / "emb-sgns.svg", "ネガティブサンプリングの図。ブレンドのベクトルを、同じ注文に入っていたトーストとは内積が大きく、でたらめに選んだキッズプレートやマグカップとは小さくなるように学ぶ")

    # 埋め込みの表を引く
    f = Fig(900, 360, "埋め込み：番号で、表の1行を引く")
    show = ["ブレンド", "カフェラテ", "トースト", "チーズケーキ", "…", "マグカップ"]
    x0, y0, cw, ch = 300, 70, 66, 34
    f.text(x0 - 20, y0 + 22, "次元 →", size=12, anchor="end", color=C.GRAY_D)
    for j in range(6):
        f.text(x0 + j * cw + cw / 2, y0 + 22, f"{j + 1}" if j < 5 else "…16", size=12, color=C.GRAY_D)
    for r, name in enumerate(show):
        y = y0 + 34 + r * ch
        hi = name == "トースト"
        f.text(x0 - 20, y + 22, f"{items.index(name)}  {name}" if name != "…" else "…", size=12.5, anchor="end",
               weight="bold" if hi else "normal", color=C.TEAL if hi else C.INK)
        for j in range(6):
            v = "…" if (name == "…" or j == 5) else fmt(E[items.index(name), j], 2)
            f.rect(x0 + j * cw, y, cw, ch, fill=C.TEAL_L if hi else C.WHITE, stroke=C.TEAL if hi else C.GRAY_D, rx=0, sw=1.1)
            f.text(x0 + j * cw + cw / 2, y + 22, v, size=12, mono=True)
    f.text(x0 + 3 * cw, y0 + 34 + 6 * ch + 28, f"表の大きさ：商品{len(items)}個 × 16次元。学習で決まる数", size=12.5, color=C.GRAY_D)
    f.text(30, 70, "「トースト」", size=14, anchor="start", weight="bold")
    f.text(30, 92, f"→ 番号 {items.index('トースト')}", size=13, anchor="start")
    f.text(30, 114, "→ その行の16個の数", size=13, anchor="start")
    f.text(30, 270, "LLMでも同じ：", size=13, anchor="start", weight="bold", color=C.CORAL)
    f.text(30, 292, "トークン番号 → 表の1行", size=13, anchor="start", color=C.CORAL)
    f.text(30, 314, "（語彙の数 × 数千次元）", size=12, anchor="start", color=C.CORAL)
    f.save(OUT / "emb-lookup.svg", "埋め込みの表の図。商品の番号で、16個の数が並んだ表の1行を引く。LLMでも、トークン番号で同じように表の1行を引く")


# ---------------------------------------------------------------- 007 Attention
ITEM_NAMES = ["ブレンド", "カフェラテ", "トースト", "プリン", "スープ", "パスタ", "スコーン", "ヨーグルト"]
PRICES = [380, 400, 420, 450, 480, 500, 520, 550, 580, 600]


def l007():
    import json

    lk = mod(ANS / "A01-AIML-007/lookup.py", "lookup")
    plt = mpl_setup()

    # Q・K・V の考え方（設計した重みで、実際に計算した値）
    menu = [(0, 4), (2, 2), (3, 3), (4, 5), (1, 6)]
    seq = [("pair", i, p) for i, p in menu] + [("query", 2)]
    ans, w = lk.answer(seq, lk.make_weights(10.0))
    print("007 qkv:", ans, w.round(3))
    f = Fig(940, 430, "Attention：質問（Q）と見出し（K）が合うところの、中身（V）を集める")
    f.box(30, 70, 170, 54, "?トースト", sub="質問のトークン", fill=C.CORAL_L, stroke=C.CORAL, size=15)
    f.text(115, 150, "Q：探しているもの", size=12.5, color=C.CORAL, weight="bold")
    f.text(115, 168, "「トースト」", size=12.5, color=C.CORAL)
    y0 = 70
    for k, (tok, wt) in enumerate(zip(seq[:-1], w[:-1])):
        y = y0 + k * 62
        name, price = ITEM_NAMES[tok[1]], PRICES[tok[2]]
        hi = tok[1] == 2
        f.box(300, y, 150, 46, name, sub="K：見出し", fill=C.TEAL_L if hi else C.WHITE, stroke=C.TEAL if hi else C.GRAY_D, size=13.5)
        f.box(460, y, 110, 46, f"{price}円", sub="V：中身", fill=C.MUSTARD_L if hi else C.WHITE, stroke=C.MUSTARD if hi else C.GRAY_D, size=13.5)
        f.line(200, 97, 300, y + 23, color=C.CORAL if hi else C.GRAY, sw=2.2 if hi else 1)
        bw = wt * 200
        f.rect(600, y + 10, max(bw, 2), 26, fill=C.TEAL if hi else C.GRAY_D, stroke="none", rx=3, sw=0)
        f.text(610 + max(bw, 2), y + 28, f"{wt:.2f}", size=12.5, anchor="start", weight="bold" if hi else "normal")
    f.text(700, 58, "重み（softmax。合計1）", size=12.5, color=C.GRAY_D)
    f.text(470, 395, f"答え ＝ 重み × 中身 を足したもの → いちばん大きいのは {PRICES[ans]}円", size=14, weight="bold")
    f.text(470, 418, f"（質問自身への重みは {w[-1]:.2f}。質問は「中身」を持たない）", size=12, color=C.GRAY_D)
    f.save(OUT / "attn-qkv.svg", "Attentionの図。質問「トースト」がQ、各メニューの商品名がK、値段がV。QとKが合うトーストの行に重み0.87が集まり、答えは420円になる")

    # 行列で書くと
    f = Fig(940, 360, "行列で書く：すべての位置が、自分より前の位置を見る（因果マスク）")
    n = 5
    cx, cy, c = 330, 90, 34
    labels = ["こ", "も", "れ", "び", "の"]
    rng = np.random.default_rng(3)
    S = rng.normal(0, 1, (n, n))
    S = np.where(np.tril(np.ones((n, n))) > 0, S, -np.inf)
    W = np.exp(S - S.max(1, keepdims=True)); W = W / W.sum(1, keepdims=True)
    for i in range(n):
        f.text(cx - 14, cy + i * c + 22, labels[i], size=13, anchor="end")
        f.text(cx + i * c + c / 2, cy - 8, labels[i], size=13)
        for j in range(n):
            if j > i:
                f.rect(cx + j * c, cy + i * c, c, c, fill=C.GRAY, stroke=C.WHITE, rx=0, sw=1)
                f.text(cx + j * c + c / 2, cy + i * c + 22, "×", size=12, color=C.GRAY_D)
            else:
                a = W[i, j]
                col = f"rgba(31,111,120,{0.15 + 0.85 * a:.2f})"
                f.rect(cx + j * c, cy + i * c, c, c, fill=col, stroke=C.WHITE, rx=0, sw=1)
                f.text(cx + j * c + c / 2, cy + i * c + 22, f"{a:.2f}".lstrip("0"), size=10.5, color=C.WHITE if a > 0.45 else C.INK)
    f.text(cx + n * c / 2, cy + n * c + 26, "重み（n × n）。行ごとに合計1", size=12.5, weight="bold")
    f.box(30, 90, 200, 50, "Q K^T ÷ √d", sub="全部の組の、合い具合", fill=C.WHITE, mono=True, size=14)
    f.box(30, 160, 200, 50, "未来を −∞ に", sub="まだ書いていない文字は見ない", fill=C.GRAY, size=14)
    f.box(30, 230, 200, 50, "softmax（行ごと）", sub="合計1の重みにする", fill=C.TEAL_L, stroke=C.TEAL, size=14)
    f.arrow(130, 140, 130, 160); f.arrow(130, 210, 130, 230)
    f.arrow(230, 255, cx - 40, 170, color=C.TEAL)
    f.box(560, 90, 150, 170, "× V", sub="重みで中身を\n混ぜる", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=18)
    f.arrow(cx + n * c + 10, 175, 560, 175, color=C.MUSTARD)
    f.box(760, 115, 150, 120, "出力", sub="位置ごとに\n周りを混ぜた\nベクトル", fill=C.WHITE, size=16)
    f.arrow(710, 175, 760, 175)
    f.text(470, 340, "長さ n の文では、重みの表が n × n になる。長さが2倍なら、計算もメモリも約4倍", size=12.5, color=C.CORAL, weight="bold")
    f.save(OUT / "attn-matrix.svg", "Attentionを行列で書いた図。QとKの全部の組の合い具合を計算し、未来の位置をマイナス無限大にしてからsoftmaxで重みにし、Vを混ぜて出力にする。重みの表は長さnの2乗の大きさ")

    # 学習した Attention
    info = json.loads((ANS / "A01-AIML-007/experiment/train.json").read_text())
    curve = info["curve"]
    fig = plt.figure(figsize=(11.5, 4.2))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.6, 1, 1, 1], wspace=0.35)
    ax = fig.add_subplot(gs[0])
    st = [c["step"] for c in curve]
    ax.plot(st, [c["test_acc"] for c in curve], color=C.TEAL, lw=1.8, label="正解率（学習に使っていない2000問）")
    ax.plot(st, [c["attn_on_right"] for c in curve], color=C.CORAL, lw=1.8, ls="--", label="正しい行への重み（平均）")
    ax.set_xscale("log"); ax.set_ylim(0, 1.02)
    ax.set_xlabel("学習の回数（ステップ、対数）")
    ax.legend(fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.2), frameon=False)
    ax.set_title("1層のAttentionを、でたらめな重みから学習", loc="left", fontsize=10.5)
    where = info["where"]
    for k, step in enumerate(["10", "100", "8000"]):
        ax2 = fig.add_subplot(gs[k + 1])
        A = np.array(info["snaps"][step])
        ax2.imshow(A, cmap="BuGn", vmin=0, vmax=1, aspect="auto")
        for r, wpos in enumerate(where):
            ax2.add_patch(__import__("matplotlib").patches.Rectangle((wpos - 0.5, r - 0.5), 1, 1, fill=False, ec=C.CORAL, lw=1.8))
        ax2.set_xticks(range(6)); ax2.set_xticklabels(["1", "2", "3", "4", "5", "質問"], fontsize=8.5)
        ax2.set_yticks(range(8)); ax2.set_yticklabels([f"問{r + 1}" for r in range(8)], fontsize=8.5)
        ax2.set_title(f"{step}回目の重み", fontsize=10.5)
        ax2.grid(False)
    mpl_save(fig, OUT / "attn-learned.svg")
    last = curve[-1]
    print("007 learned:", last)

    # 計算の重さと √d
    cinfo = json.loads((ANS / "A01-AIML-007/experiment/cost.json").read_text())
    cost = cinfo["cost"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.7))
    nn_ = [c["n"] for c in cost]
    axes[0].plot(nn_, [c["s"] * 1000 for c in cost], "o-", color=C.TEAL, lw=1.8, label="計算の時間（ミリ秒）")
    axes[0].plot(nn_, [c["weights_mb"] for c in cost], "s--", color=C.CORAL, lw=1.8, label="重みの表のメモリ（MB）")
    axes[0].set_xscale("log", base=2); axes[0].set_yscale("log"); axes[0].minorticks_off()
    axes[0].set_xticks(nn_); axes[0].set_xticklabels([str(v) for v in nn_])
    axes[0].set_xlabel("文の長さ n（トークン）")
    axes[0].legend(fontsize=9.5)
    axes[0].set_title("長さが2倍で、時間もメモリも約4倍（1ヘッド・64次元）", loc="left", fontsize=10.5)
    sc = cinfo["scale"]
    dd = [r["d"] for r in sc]
    axes[1].plot(dd, [r["unscaled_max"] for r in sc], "o-", color=C.CORAL, lw=1.8, label="√d で割らない")
    axes[1].plot(dd, [r["scaled_max"] for r in sc], "s-", color=C.TEAL, lw=1.8, label="√d で割る")
    axes[1].set_xscale("log", base=2); axes[1].minorticks_off()
    axes[1].set_xticks(dd); axes[1].set_xticklabels([str(v) for v in dd])
    axes[1].set_ylim(0, 1)
    axes[1].set_xlabel("Q・K の次元 d")
    axes[1].set_ylabel("いちばん大きい重み（平均）")
    axes[1].legend(fontsize=9.5, loc="center right")
    axes[1].set_title("でたらめな Q・K（64個から選ぶ）での重み", loc="left", fontsize=10.5)
    mpl_save(fig, OUT / "attn-cost.svg")


# ---------------------------------------------------------------- 008 小さな GPT
def l008():
    import json

    bpe = mod(ANS / "A01-AIML-005/bpe.py", "bpe")
    tokviz = mod(ANS / "A01-AIML-005/tokviz.py", "tokviz")
    tr = (ROOT / "1-workspace/14-aiml/05-tokenizer/data/train.txt").read_text(encoding="utf-8")
    tok = bpe.BPE()
    tok.train(tr, 512)

    # 次のトークンを当てる問題
    pieces = tokviz.pieces(tok, "ファイルを作って、コードを書きます")[:9]
    print("008 shift pieces:", pieces)
    n = len(pieces) - 1
    cw = 92
    f = Fig(150 + cw * n + 30, 326, "1つの文から、「次のトークンを当てる」問題を、たくさん作る")
    x0 = 150
    f.text(130, 108, "入力 x", size=14, anchor="end", weight="bold")
    f.text(130, 228, "正解 y", size=14, anchor="end", weight="bold", color=C.CORAL)
    for i in range(n):
        cx = x0 + i * cw
        f.box(cx, 84, cw - 10, 38, pieces[i], fill=C.TEAL_L, stroke=C.TEAL, size=14, weight="normal")
        f.box(cx, 204, cw - 10, 38, pieces[i + 1], fill=C.CORAL_L, stroke=C.CORAL, size=14, weight="normal")
        f.text(cx + (cw - 10) / 2, 72, f"位置{i}", size=11, color=C.GRAY_D)
        f.arrow(cx + (cw - 10) / 2, 124, cx + (cw - 10) / 2, 202, color=C.GRAY_D, sw=1.2)
    f.text(x0 + cw * n / 2, 280, f"y は x を1つ右へずらしたもの。{n}トークンの切り出しから、{n}問を同時に学べる", size=13, weight="bold")
    f.text(x0 + cw * n / 2, 304, "位置 i では、i 番目までだけを見て次を当てる（因果マスク）。答えを見ずに当てる練習になる", size=12, color=C.GRAY_D)
    f.save(OUT / "gpt-shift.svg", "次のトークンを当てる問題の図。入力の各位置の下に、1つ右のトークンが正解として並ぶ。位置iでは、i番目までを見て次を当てる")

    # GPT の組み立て
    f = Fig(940, 650, "小さな GPT：これまでのレッスンの部品を、つなげる")
    cx, w = 150, 320
    tx = cx + w + 56

    def blk(y, label, sub=None, fill=C.WHITE, stroke=C.INK, h=44):
        f.box(cx, y, w, h, label, sub=sub, fill=fill, stroke=stroke, size=14)
        return y + h

    def tag(y, s, color=C.TEAL):
        f.pill(tx, y + 10, s, fill=color)

    def plus(y):
        f.circle(cx + w / 2, y + 11, 11, fill=C.WHITE, stroke=C.INK)
        f.text(cx + w / 2, y + 16, "＋", size=14, weight="bold")

    y = blk(60, "トークンの番号（B × T）", fill=C.GRAY, stroke=C.GRAY_D); tag(60, "14章05 トークナイザ")
    f.arrow(cx + w / 2, y, cx + w / 2, y + 22); y += 22
    tag(y + 3, "14章06 埋め込み", C.MUSTARD)
    y = blk(y, "トークンの埋め込み ＋ 位置の埋め込み", sub="（B × T × d）", fill=C.MUSTARD_L, stroke=C.MUSTARD, h=50)
    top = y + 14
    f.arrow(cx + w / 2, y, cx + w / 2, y + 44); y += 44
    a1 = y
    y = blk(y, "LayerNorm", h=34)
    f.arrow(cx + w / 2, y, cx + w / 2, y + 14); y += 14
    tag(y, "14章07 Attention")
    y = blk(y, "マルチヘッド注意（因果マスク）", fill=C.TEAL_L, stroke=C.TEAL)
    f.arrow(cx + w / 2, y, cx + w / 2, y + 16); y += 16
    plus(y)
    f.path(f"M {cx + w / 2} {a1 - 22} H {cx - 22} V {y + 11} H {cx + w / 2 - 11}", stroke=C.INK, sw=1.4)
    y += 22
    f.arrow(cx + w / 2, y, cx + w / 2, y + 22); y += 22
    a2 = y
    y = blk(y, "LayerNorm", h=34)
    f.arrow(cx + w / 2, y, cx + w / 2, y + 14); y += 14
    tag(y, "14章03 ニューラルネット", C.CORAL)
    y = blk(y, "MLP（d → 4d → d、GELU）")
    f.arrow(cx + w / 2, y, cx + w / 2, y + 16); y += 16
    plus(y)
    f.path(f"M {cx + w / 2} {a2 - 11} H {cx - 22} V {y + 11} H {cx + w / 2 - 11}", stroke=C.INK, sw=1.4)
    y += 22
    f.rect(cx - 40, top, w + 80, y + 12 - top, fill="none", stroke=C.GRAY_D, dash="6 4", rx=10, sw=1.4)
    f.text(cx + w + 30, top + 22, "× L 層", size=13, anchor="end", weight="bold", color=C.GRAY_D)
    f.text(cx - 28, a1 + 40, "残差", size=11.5, color=C.GRAY_D, anchor="end")
    f.arrow(cx + w / 2, y, cx + w / 2, y + 34); y += 34
    y = blk(y, "LayerNorm → × W_out", sub="次のトークンの点数 logits（B × T × 語彙の数）", h=50)
    f.arrow(cx + w / 2, y, cx + w / 2, y + 20); y += 20
    tag(y, "14章04 自動微分", C.CORAL)
    blk(y, "交差エントロピー → backward → Adam", fill=C.CORAL_L, stroke=C.CORAL)
    f.note(700, 300, 215, 112, "＋（残差の接続）：\n入力をそのまま足す。\n層は「足りない分」を学ぶ。\n深くしても学習が進みやすい")
    f.note(700, 430, 215, 92, "LayerNorm：\n層に入る前に、ベクトルを\n平均0・分散1にそろえる")
    f.save(OUT / "gpt-arch.svg", "小さなGPTの組み立ての図。トークンの番号を埋め込みにし、LayerNormとマルチヘッド注意と残差、LayerNormとMLPと残差の層をL回重ね、最後にW_outで次のトークンの点数を出す。各部品に、作ったレッスンの番号が付いている")

    info_path = ANS / "A01-AIML-008/experiment/gpt.json"
    if not info_path.exists():
        print("gpt.json がまだありません")
        return
    info = json.loads(info_path.read_text(encoding="utf-8"))
    plt = mpl_setup()
    main = info["main"]

    # 学習の曲線と比較
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0))
    st = [c["step"] for c in main["curve"]]
    axes[0].plot(st, [c["train"] for c in main["curve"]], color=C.TEAL, lw=1.8, label="学習データ")
    axes[0].plot(st, [c["eval"] for c in main["curve"]], color=C.CORAL, lw=1.8, label="学習に使っていない章（評価）")
    best = min(main["curve"], key=lambda c: c["eval"])
    axes[0].scatter([best["step"]], [best["eval"]], color=C.CORAL, zorder=5)
    axes[0].annotate(f"評価がいちばん低い：{best['step']}回目 {best['eval']:.2f}", (best["step"], best["eval"]),
                     xytext=(best["step"] + 500, best["eval"] - 1.2), fontsize=9.5, arrowprops=dict(arrowstyle="-", color=C.GRAY_D))
    axes[0].axhline(np.log(info["vocab"]), color=C.GRAY_D, ls=":", lw=1)
    axes[0].text(150, np.log(info["vocab"]) - 0.32, f"でたらめに当てたとき（log {info['vocab']}）", fontsize=9, ha="left", color=C.GRAY_D)
    axes[0].set_ylim(0.6, 6.7)
    axes[0].set_xlabel("学習の回数（ステップ）"); axes[0].set_ylabel("損失（交差エントロピー）")
    axes[0].legend(fontsize=9.5, loc="center right")
    axes[0].set_title("2層・4ヘッド・64次元（約17万パラメータ）", loc="left", fontsize=10.5)
    names = {0: "Attention なし（0層）", 1: "1層", 8: "2層・読む長さ8"}
    styles = [(C.GRAY_D, "--"), (C.MUSTARD, "-"), (C.TEAL, ":")]
    for (col, ls), r in zip(styles, info["compare"]):
        key = 8 if r["cfg"]["ctx"] == 8 else r["cfg"]["n_layers"]
        per = 32 * r["cfg"]["ctx"]
        axes[1].plot([c["step"] * per for c in r["curve"]], [c["eval"] for c in r["curve"]], color=col, ls=ls, lw=1.8, label=names[key])
    axes[1].plot([s_ * 32 * 64 for s_ in st], [c["eval"] for c in main["curve"]], color=C.CORAL, lw=2, label="2層・読む長さ64")
    axes[1].set_xscale("log")
    axes[1].set_xlabel("学習で読んだトークンの数（対数）"); axes[1].set_ylabel("評価の損失")
    axes[1].legend(fontsize=9.5, loc="upper left")
    axes[1].set_title("組み立てを変えると（評価の損失）", loc="left", fontsize=10.5)
    lo = min(c["eval"] for r in info["compare"] + [main] for c in r["curve"])
    axes[1].set_ylim(lo - 0.2, lo + 2.2)
    mpl_save(fig, OUT / "gpt-curve.svg")
    for r in info["compare"] + [main]:
        b = min(r["curve"], key=lambda c: c["eval"])
        print("008 cfg", r["cfg"], "best eval", round(b["eval"], 3), "at", b["step"], "tokens", b["step"] * 32 * r["cfg"]["ctx"],
              "last", round(r["curve"][-1]["eval"], 3), "train last", round(r["curve"][-1]["train"], 3), "params", r["params"], "sec", round(r["sec"]))

    data_path = ANS / "A01-AIML-008/experiment/data.json"
    if data_path.exists():
        dinfo = json.loads(data_path.read_text(encoding="utf-8"))
        fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8), gridspec_kw={"width_ratios": [1.5, 1]})
        cols = [C.GRAY_D, C.MUSTARD, C.CORAL]
        for col, r in zip(cols, dinfo):
            axes[0].plot([c["step"] for c in r["curve"]], [c["eval"] for c in r["curve"]], color=col, lw=1.8,
                         label=f"学習データ {r['tokens']:,}トークン")
            b = min(r["curve"], key=lambda c: c["eval"])
            axes[0].scatter([b["step"]], [b["eval"]], color=col, zorder=5)
            print("008 data", r["tokens"], "best", round(b["eval"], 3), "at", b["step"], "last", round(r["curve"][-1]["eval"], 3))
        axes[0].set_xlabel("学習の回数（ステップ）"); axes[0].set_ylabel("評価の損失")
        axes[0].legend(fontsize=9.5, loc="upper right")
        axes[0].set_title("データが多いほど、覚えすぎが始まるのが遅い（点＝いちばん低いところ）", loc="left", fontsize=10.5)
        lo = min(c["eval"] for r in dinfo for c in r["curve"])
        axes[0].set_ylim(lo - 0.2, lo + 2.6)
        bests = [min(c["eval"] for c in r["curve"]) for r in dinfo]
        axes[1].bar(range(3), bests, color=cols, width=0.6)
        for i, v in enumerate(bests):
            axes[1].text(i, v + 0.03, f"{v:.2f}", ha="center", fontsize=10)
        axes[1].set_xticks(range(3)); axes[1].set_xticklabels([f"{r['tokens'] // 1000}千" for r in dinfo])
        axes[1].set_ylim(min(bests) - 0.4, max(bests) + 0.25)
        axes[1].set_xlabel("学習データ（トークン）"); axes[1].set_ylabel("いちばん低い評価の損失")
        axes[1].set_title("データの量と、いちばん良い成績", loc="left", fontsize=10.5)
        mpl_save(fig, OUT / "gpt-data.svg")

    # 作った文
    samples = main["samples"]
    f = Fig(940, 80 + 74 * len(samples), f"「{info['prompt']}」に続けて40トークン作らせる（学習の途中で）")
    y = 64
    for step, text in samples.items():
        body = "".join("⏎" if ch == "\n" else ("�" if ord(ch) < 32 or 127 <= ord(ch) < 160 else ch) for ch in text)
        body = body[len(info["prompt"]):]
        f.pill(30, y + 4, f"{step}回目", fill=C.TEAL if step != "0" else C.GRAY_D)
        off = f.width_of(info["prompt"], 13.5) + 4
        lines, cur, limit = [], "", 760 - off
        for ch in body:
            if f.width_of(cur + ch, 13.5) > limit:
                lines.append(cur)
                cur, limit = "", 760
            cur += ch
        lines.append(cur)
        f.text(140, y + 21, info["prompt"], size=13.5, anchor="start", weight="bold", color=C.CORAL)
        f.text(140 + off, y + 21, lines[0], size=13.5, anchor="start")
        for k, ln in enumerate(lines[1:3]):
            f.text(140, y + 21 + (k + 1) * 20, ln, size=13.5, anchor="start")
        y += 74
    f.save(OUT / "gpt-samples.svg", "学習の途中で作らせた文の図。0回目はでたらめな文字の並び、学習が進むと、日本語らしい言葉や「こもれび珈琲」の文に近い並びになる")
    for step, text in samples.items():
        print("008 sample", step, repr(text))

    # 注意の重み
    stats = info["head_stats"]
    for s_ in stats:
        print("008 head", s_)
    prev_head = max(stats, key=lambda s_: s_["prev"])
    other = max([s_ for s_ in stats if s_ is not prev_head], key=lambda s_: s_["self"] + s_["first"])
    att = info["attn_sentence"]
    lab = [p.replace("\n", "⏎") for p in att["pieces"]]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4))
    for ax, hs, title in ((axes[0], prev_head, "直前を多めに見るヘッド"), (axes[1], other, "別のヘッド")):
        W = np.array(att["weights"][hs["layer"]][hs["head"]])
        ax.imshow(W, cmap="BuGn", vmin=0, vmax=1)
        ax.set_xticks(range(len(lab))); ax.set_xticklabels(lab, fontsize=8, rotation=90)
        ax.set_yticks(range(len(lab))); ax.set_yticklabels(lab, fontsize=8)
        ax.set_title(f"{title}（{hs['layer'] + 1}層目・ヘッド{hs['head'] + 1}）", fontsize=10.5)
        ax.set_xlabel("見られる位置（前のトークン）"); ax.set_ylabel("見る位置")
        ax.grid(False)
    mpl_save(fig, OUT / "gpt-attn.svg")
    print("008 attn heads:", prev_head, other)


# ---------------------------------------------------------------- 009 サンプリング
def clean_text(text: str) -> str:
    return "".join("⏎" if ch == "\n" else ("�" if ord(ch) < 32 or 127 <= ord(ch) < 160 else ch) for ch in text)


def l009():
    import json

    info = json.loads((ANS / "A01-AIML-009/experiment/sampling.json").read_text(encoding="utf-8"))
    plt = mpl_setup()
    dist = info["dist"]
    lab = [clean_text(p_) for p_ in dist["pieces"]]

    # 温度で確率の形が変わる
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6), sharey=True)
    for ax, (t, col) in zip(axes, (("0.5", C.TEAL), ("1.0", C.MUSTARD), ("2.0", C.CORAL))):
        v = dist["probs"][t]
        ax.bar(range(len(v)), v, color=col)
        ax.set_xticks(range(len(v))); ax.set_xticklabels(lab, fontsize=9, rotation=90)
        ax.set_title(f"温度 {t}（いちばん上 {v[0]:.0%}）", fontsize=10.5)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("次のトークンの確率")
    fig.suptitle(f"「{info['dist_prompt']}」の次のトークン（確率の高い12個）", fontsize=11, x=0.01, ha="left", y=1.04)
    mpl_save(fig, OUT / "samp-temp.svg")
    print("009 dist:", lab, {k: [round(x, 3) for x in v[:4]] for k, v in dist["probs"].items()}, dist["top_p_0.8"], dist["top_p_0.95"])

    # top-k と top-p
    v = np.array(dist["probs"]["1.0"])
    cum = np.cumsum(v)
    f = Fig(940, 400, "top-k は「上から何個」、top-p は「上から足して何割まで」で切る")
    x0, y0, bw, H = 90, 330, 56, 230
    vmax = v.max()
    k = 3
    n_p = int(np.searchsorted(cum, 0.5) + 1)
    for i, val in enumerate(v):
        h = val / vmax * H
        f.rect(x0 + i * bw, y0 - h, bw - 10, h, fill=C.TEAL if i < k else C.GRAY, stroke="none", rx=2, sw=0)
        f.text(x0 + i * bw + (bw - 10) / 2, y0 - h - 6, f"{val:.0%}", size=11)
        f.text(x0 + i * bw + (bw - 10) / 2, y0 + 18, lab[i], size=12)
        f.text(x0 + i * bw + (bw - 10) / 2, y0 + 36, f"{cum[i]:.0%}", size=10.5, color=C.CORAL)
    f.text(x0 - 10, y0 + 36, "足した値", size=10.5, color=C.CORAL, anchor="end")
    kx = x0 + k * bw - 5
    f.line(kx, 70, kx, y0, color=C.TEAL, sw=2, dash="6 4")
    f.text(kx - 6, 82, f"top-k＝{k}：ここまで", size=12.5, anchor="end", color=C.TEAL, weight="bold")
    px = x0 + n_p * bw - 5
    f.line(px, 100, px, y0 + 44, color=C.CORAL, sw=2, dash="6 4")
    f.text(px + 6, 112, f"top-p＝0.5：足して50%以上になるまで（{n_p}個）", size=12.5, anchor="start", color=C.CORAL, weight="bold")
    f.text(470, 392, f"切ったあと、残ったトークンの確率を合計1に直してから選ぶ。top-p＝0.8 なら {dist['top_p_0.8']}個、0.95 なら {dist['top_p_0.95']}個が残る", size=12, color=C.GRAY_D)
    f.save(OUT / "samp-filter.svg", f"top-kとtop-pの図。確率の高い順に並べたトークンのうち、top-k＝3は上から3個を、top-p＝0.5は確率を足して50%以上になるまでの{n_p}個を残す")
    print("009 filter: top-p 0.5 keeps", n_p)

    # らしさと多様さ
    res = info["results"]
    temps = [r for r in res if "temperature" in r["options"]]
    ks = [r for r in res if "k" in r["options"]]
    ps = [r for r in res if "threshold" in r["options"]]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2), gridspec_kw={"width_ratios": [1.35, 1]})
    ax = axes[0]
    ax.plot([r["distinct2"] for r in temps], [r["logprob"] for r in temps], "o-", color=C.TEAL, lw=1.6, label="温度を変える")
    for r in temps:
        t = r["options"]["temperature"]
        off = (6, 6) if t < 0.5 else (8, -3)
        ax.annotate(f"温度{t}", (r["distinct2"], r["logprob"]), xytext=off, textcoords="offset points", fontsize=8.5, color=C.TEAL)
    ax.plot([r["distinct2"] for r in ks], [r["logprob"] for r in ks], "s-", color=C.MUSTARD, ms=7, lw=1, label="top-k（温度1）")
    ax.plot([r["distinct2"] for r in ps], [r["logprob"] for r in ps], "^-", color=C.CORAL, ms=7, lw=1, label="top-p（温度1）")
    ax.annotate("k=3", (ks[0]["distinct2"], ks[0]["logprob"]), xytext=(-22, -15), textcoords="offset points", fontsize=8.5, color="#9a6b00")
    ax.annotate("k=40", (ks[-1]["distinct2"], ks[-1]["logprob"]), xytext=(-34, -6), textcoords="offset points", fontsize=8.5, color="#9a6b00")
    ax.annotate("p=0.5", (ps[0]["distinct2"], ps[0]["logprob"]), xytext=(-12, 9), textcoords="offset points", fontsize=8.5, color=C.CORAL)
    ax.annotate("p=0.95", (ps[-1]["distinct2"], ps[-1]["logprob"]), xytext=(-44, 2), textcoords="offset points", fontsize=8.5, color=C.CORAL)
    ax.set_xlabel("多様さ（8本の文の 2-gram のうち、種類の割合）")
    ax.set_ylabel("らしさ（モデルが付けた log 確率の平均）")
    ax.legend(fontsize=9, loc="lower left")
    ax.set_title("右上ほど良いが、両方は取れない", loc="left", fontsize=10.5)
    ax = axes[1]
    tt = [r["options"]["temperature"] for r in temps]
    ax.plot(tt, [r["repeat4"] * 100 for r in temps], "o-", color=C.TEAL, lw=1.6, label="同じ4トークンのくり返し")
    ax.plot(tt, [r["broken"] * 100 for r in temps], "s--", color=C.CORAL, lw=1.6, label="文字化け（�）")
    ax.set_xlabel("温度"); ax.set_ylabel("割合（%）")
    ax.legend(fontsize=9)
    ax.set_title("低い温度はくり返し、高い温度は文字化け", loc="left", fontsize=10.5)
    mpl_save(fig, OUT / "samp-trade.svg")
    for r in res:
        print("009", r["options"], round(r["distinct2"], 3), round(r["repeat4"], 3), round(r["logprob"], 3), round(r["broken"], 3))

    # 作った文
    show = [("温度 0", res[0]), ("温度 0.7", res[3]), ("温度 1.0", res[4]), ("温度 2.0", res[7]), ("top-p 0.5", ps[0])]
    f = Fig(940, 70 + 66 * len(show), f"「{info['prompt']}」に続けて50トークン作らせる")
    y = 60
    for name, r in show:
        text = clean_text(r["texts"][0])[len(info["prompt"]):]
        f.pill(24, y + 4, name, fill=C.CORAL if "p" in name else C.TEAL)
        off = f.width_of(info["prompt"], 13) + 4
        lines, cur, limit = [], "", 780 - off
        for ch in text:
            if f.width_of(cur + ch, 13) > limit:
                lines.append(cur)
                cur, limit = "", 780
            cur += ch
        lines.append(cur)
        f.text(130, y + 21, info["prompt"], size=13, anchor="start", weight="bold", color=C.CORAL)
        f.text(130 + off, y + 21, lines[0], size=13, anchor="start")
        if len(lines) > 1:
            f.text(130, y + 41, lines[1] + ("…" if len(lines) > 2 else ""), size=13, anchor="start")
        y += 66
    f.save(OUT / "samp-texts.svg", "設定ごとに作らせた文の図。温度0は同じ言葉のくり返し、温度2.0は文字化けの多いでたらめな文、温度0.7やtop-p 0.5はその間")


# ---------------------------------------------------------------- 010 RAG
def l010():
    import json

    srch = mod(ANS / "A01-AIML-010/search.py", "search")
    data = ROOT / "1-workspace/14-aiml/10-rag/data"
    docs = srch.load_docs(data / "docs")
    chunks = [c for d, t in docs.items() for c in srch.chunk(d, t, 200, 50)]
    bm = srch.BM25(chunks)
    info = json.loads((ANS / "A01-AIML-010/experiment/rag.json").read_text(encoding="utf-8"))
    plt = mpl_setup()

    # 流れ
    f = Fig(940, 400, "RAG：質問に合う資料を探して、AIへの指示に入れる")
    f.box(30, 70, 150, 56, "お店の資料", sub="24ファイル", fill=C.GRAY, stroke=C.GRAY_D)
    f.arrow(180, 98, 220, 98)
    f.box(220, 70, 150, 56, "切り分ける", sub="200文字ずつ", fill=C.WHITE)
    f.arrow(370, 98, 410, 98)
    f.box(410, 64, 170, 68, "索引", sub="キーワード（BM25）\n意味のベクトル（LSA）", fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(305, 160, "（前もって1回だけ）", size=11.5, color=C.GRAY_D)
    f.box(30, 230, 150, 56, "質問", sub="お客さまから", fill=C.CORAL_L, stroke=C.CORAL)
    f.arrow(180, 258, 410, 258)
    f.box(410, 224, 170, 68, "探す", sub="上位 k 件の切れ端", fill=C.TEAL_L, stroke=C.TEAL)
    f.arrow(495, 132, 495, 224, color=C.MUSTARD)
    f.arrow(580, 258, 630, 258)
    f.box(630, 214, 140, 88, "指示文", sub="資料（出典つき）\n＋質問\n＋答え方の決まり", fill=C.WHITE)
    f.arrow(770, 258, 800, 258)
    f.box(800, 224, 110, 68, "AI", sub="答え＋出典", fill=C.TEAL, stroke=C.TEAL, color=C.WHITE)
    f.note(410, 322, 360, 54, "ここで外すと、AIは正しく答えられない。\nだから「探す」を、答えとは別に測る（recall@k）")
    f.arrow(495, 322, 495, 294, color=C.CORAL)
    f.save(OUT / "rag-flow.svg", "RAGの流れの図。お店の資料を切り分けて索引を作っておき、質問が来たら上位k件の切れ端を探して、出典つきで指示文に入れ、AIが答えと出典を返す。探す段階で外すと、AIは正しく答えられない")

    # BM25 の中身
    q = "本店の定休日は何曜日ですか？"
    res = bm.search(q, 1)
    top = res[0][0]
    qg = list(dict.fromkeys(srch.bigrams(q)))
    tg = set(srch.bigrams(top["text"]))
    f = Fig(940, 360, "BM25：質問と切れ端に共通する「2文字の組」を、めずらしさで重みづけして足す")
    f.text(30, 74, "質問", size=13, anchor="start", weight="bold", color=C.CORAL)
    f.text(80, 74, q, size=14, anchor="start")
    x = 30
    f.text(30, 112, "2文字の組", size=12, anchor="start", color=C.GRAY_D)
    x = 110
    for g in qg:
        matched = g in tg
        w = f.width_of(g, 13) + 14
        f.rect(x, 96, w, 26, fill=C.TEAL_L if matched else C.WHITE, stroke=C.TEAL if matched else C.GRAY_D, rx=4, sw=1.2)
        f.text(x + w / 2, 114, g, size=13)
        x += w + 5
    f.text(30, 150, "青い組は、いちばん点の高い切れ端（" + top["id"] + "）にも出てくる組", size=12, anchor="start", color=C.TEAL)
    rows = sorted(((g, bm.idf[g]) for g in qg if g in bm.idf), key=lambda t: -t[1])
    show = rows[:3] + rows[-3:]
    f.text(30, 190, "めずらしさ（idf）：多くの切れ端に出る組ほど小さい", size=13, anchor="start", weight="bold")
    vmax = max(v for _, v in show)
    for i, (g, v) in enumerate(show):
        y = 206 + i * 22
        n_with = sum(1 for t in bm.tf if g in t)
        f.text(70, y + 14, g, size=12.5, anchor="end")
        f.rect(80, y + 2, v / vmax * 260, 16, fill=C.MUSTARD if i < 3 else C.GRAY_D, stroke="none", rx=2, sw=0)
        f.text(86 + v / vmax * 260, y + 15, f"{v:.2f}（{len(chunks)}個中{n_with}個に出る）", size=11.5, anchor="start")
    f.note(560, 186, 350, 150, "点数 ＝ Σ めずらしさ × 出てくる回数の効き目\n\n・同じ組が何度出ても、効き目は頭打ち\n・長い切れ端は、少し割り引く\n・日本語は単語の区切りがないので、\n　2文字の組で代わりにする")
    f.save(OUT / "rag-bm25.svg", "BM25の図。質問を2文字の組に分け、いちばん点の高い切れ端にも出てくる組を色で示す。定休や曜日のような、めずらしい組ほど重みが大きく、ですや本店のように多くの切れ端に出る組は重みが小さい")
    print("010 bm25 top:", top["id"], [(g, round(v, 2)) for g, v in show])

    # 測った結果
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), gridspec_kw={"width_ratios": [1.15, 1, 1.1]})
    sz = info["sizes"]
    cols = {"BM25": C.TEAL, "LSA": C.MUSTARD, "Hybrid": C.CORAL}
    for name, col in cols.items():
        axes[0].plot([r["size"] for r in sz], [r[name]["all"] for r in sz], "o-", color=col, lw=1.8, label=name)
    axes[0].set_xscale("log", base=2); axes[0].minorticks_off()
    axes[0].set_xticks([r["size"] for r in sz]); axes[0].set_xticklabels([str(r["size"]) for r in sz])
    axes[0].set_ylim(0.5, 0.9)
    axes[0].set_xlabel("切れ端の長さ（文字）"); axes[0].set_ylabel("recall@3")
    axes[0].legend(fontsize=9, loc="lower right")
    axes[0].set_title("切れ端の長さ", loc="left", fontsize=10.5)
    ks = info["ks"]
    ax = axes[1]
    ax.plot([r["k"] for r in ks], [r["BM25"] for r in ks], "o-", color=C.TEAL, lw=1.8, label="BM25")
    ax.plot([r["k"] for r in ks], [r["LSA"] for r in ks], "s--", color=C.MUSTARD, lw=1.8, label="LSA")
    ax.set_ylim(0.5, 0.9); ax.set_xlabel("渡す切れ端の数 k"); ax.set_ylabel("recall@k")
    ax.set_xticks([r["k"] for r in ks])
    ax2 = ax.twinx()
    ax2.bar([r["k"] for r in ks], [r["prompt_chars"] for r in ks], color=C.GRAY, alpha=0.6, width=0.6, zorder=0)
    ax2.set_ylabel("指示文の長さ（文字）", color=C.GRAY_D); ax2.grid(False)
    ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
    ax.legend(fontsize=9, loc="lower right")
    ax.set_title("たくさん渡すほど当たるが、長くなる", loc="left", fontsize=10.5)
    s200 = next(r for r in sz if r["size"] == 200)
    types = [("same", "同じ言葉"), ("para", "言い換え"), ("code", "商品番号")]
    w = 0.26
    for i, (name, col) in enumerate(cols.items()):
        axes[2].bar(np.arange(3) + (i - 1) * w, [s200[name][t] for t, _ in types], width=w, color=col, label=name)
    axes[2].set_xticks(range(3)); axes[2].set_xticklabels([f"{lab}\n（{info['n_questions'][t]}問）" for t, lab in types])
    axes[2].set_ylim(0, 1.3); axes[2].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); axes[2].set_ylabel("recall@3")
    axes[2].legend(fontsize=9, loc="upper center", ncol=3, columnspacing=0.8, handlelength=1.2)
    axes[2].set_title("質問の種類ごと（200文字）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "rag-measure.svg")
    print("010 sizes:", [(r["size"], r["chunks"], {n: round(r[n]["all"], 3) for n in cols}, round(r["prompt_chars"])) for r in sz])
    print("010 types200:", {n: {t: round(s200[n][t], 2) for t, _ in types} for n in cols})
    print("010 ks:", [(r["k"], round(r["BM25"], 3), round(r["LSA"], 3), round(r["prompt_chars"])) for r in ks])
    print("010 dims:", info["dims"])

    # 答えのない質問
    pq = sorted(info["per_question"], key=lambda r: r["bm25_top"])
    fig, ax = plt.subplots(figsize=(10, 7.2))
    def kind(r):
        return "none" if r["type"] == "none" else ("hit" if r["bm25_hit"] else "miss")
    colors = {"hit": C.TEAL, "miss": C.MUSTARD, "none": C.CORAL}
    ax.barh(range(len(pq)), [r["bm25_top"] for r in pq], color=[colors[kind(r)] for r in pq], height=0.7)
    ax.set_yticks(range(len(pq)))
    ax.set_yticklabels([r["question"] for r in pq], fontsize=8.5)
    ax.axvline(9, color=C.CORAL, ls="--", lw=1.2)
    ax.text(9.4, 1.5, "ここより低ければ\n「資料に答えがないかも」？", fontsize=9, color=C.CORAL, va="center")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C.TEAL, label="上位3件に答えがあった"), Patch(color=C.MUSTARD, label="外した（資料には答えがある）"),
                       Patch(color=C.CORAL, label="資料に答えがない")], fontsize=9, loc="lower right")
    ax.set_xlabel("いちばん上の切れ端の BM25 の点数")
    ax.set_ylim(-0.6, len(pq) - 0.4)
    ax.set_title("答えのない質問にも、何かしらの切れ端が返ってくる。点数で見分けられるか（30問）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "rag-none.svg")
    below = [r["id"] for r in pq if r["bm25_top"] < 9]
    print("010 below 9:", below, "answerable below:", [r["id"] for r in pq if r["bm25_top"] < 9 and r["type"] != "none"],
          "found below:", [r["id"] for r in pq if r["bm25_top"] < 9 and r["bm25_hit"]])


# ---------------------------------------------------------------- 011 LLMアプリの評価
def l011():
    import json

    info = json.loads((ANS / "A01-AIML-011/experiment/eval.json").read_text(encoding="utf-8"))
    plt = mpl_setup()

    # 評価の流れ
    f = Fig(940, 400, "評価の流れ：変えるたびに、全部の質問で測って比べる")
    f.rect(30, 66, 200, 310, fill=C.WHITE, stroke=C.GRAY_D, rx=10)
    f.text(130, 96, "評価セット", size=15, weight="bold")
    f.box(50, 140, 160, 92, "開発用（dev）", sub="30問\n見ながら直してよい", fill=C.TEAL_L, stroke=C.TEAL)
    f.box(50, 252, 160, 92, "確かめ用（test）", sub="40問\n直すときは見ない", fill=C.CORAL_L, stroke=C.CORAL)
    f.text(130, 120, "質問＋正解の資料＋答え", size=11.5, color=C.GRAY_D)
    xs = [300, 470, 640]
    labels = [("版を変える", "指示・設定・辞書"), ("全部に答えさせる", "キャッシュ・同時実行"), ("採点する", "答え・出典・断り")]
    for x, (a_, b_) in zip(xs, labels):
        f.box(x, 150, 140, 72, a_, sub=b_, fill=C.WHITE)
    f.arrow(440, 186, 470, 186)
    f.arrow(610, 186, 640, 186)
    f.box(810, 150, 110, 72, "比べる", sub="範囲つきで", fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.arrow(780, 186, 810, 186)
    f.path("M865,150 L865,114 L370,114 L370,146", stroke=C.TEAL, sw=1.8, marker=C.TEAL)
    f.text(617, 106, "dev で何度もくり返す", size=12, color=C.TEAL)
    f.arrow(210, 186, 300, 186, color=C.TEAL)
    f.arrow(210, 298, 300, 298, color=C.CORAL)
    f.box(300, 266, 300, 64, "最後に1回だけ、test で測る", sub="dev だけ良くなっていないか", fill=C.CORAL_L, stroke=C.CORAL)
    f.box(640, 266, 280, 64, "人がときどき読む", sub="自動の採点が、人の判断と合っているか", fill=C.GRAY, stroke=C.GRAY_D)
    f.arrow(710, 222, 710, 266, color=C.GRAY_D, dash="5 4")
    f.save(OUT / "eval-loop.svg", "評価の流れの図。評価セットを開発用30問と確かめ用40問に分け、版を変え、全部に答えさせ、採点し、範囲つきで比べることを開発用でくり返す。最後に1回だけ確かめ用で測り、自動の採点は人がときどき読んで確かめる")

    # 版ごとの正解率
    vs = info["versions"]
    fig, ax = plt.subplots(figsize=(11, 4.2))
    x = np.arange(len(vs))
    w = 0.36
    for j, (key, col, lab) in enumerate((("dev", C.TEAL, "開発用 dev（30問）"), ("test", C.CORAL, "確かめ用 test（40問）"))):
        acc = [v[key]["acc"] for v in vs]
        lo = [v[key]["acc"] - v[key]["ci"][0] for v in vs]
        hi = [v[key]["ci"][1] - v[key]["acc"] for v in vs]
        ax.bar(x + (j - 0.5) * w, acc, width=w, color=col, label=lab, yerr=[lo, hi], capsize=4, error_kw={"elinewidth": 1.2, "ecolor": C.INK})
        for xi, v in zip(x, vs):
            ok, n = sum(v[key][t][0] for t in ("same", "para", "code", "none")), sum(v[key][t][1] for t in ("same", "para", "code", "none"))
            ax.text(xi + (j - 0.5) * w, 0.02, f"{ok}/{n}", ha="center", va="bottom", fontsize=9, color=C.WHITE, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([v["name"].replace("（", "\n（") for v in vs], fontsize=9.5)
    ax.set_ylim(0, 1); ax.set_ylabel("正解率")
    ax.legend(fontsize=9.5, loc="upper left")
    ax.set_title("版ごとの正解率。黒い線は95%の範囲（ブートストラップ）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "eval-versions.svg")

    # 「簡潔に」で悪くなった例
    ex = info["concise_examples"][:4]
    f = Fig(940, 90 + 78 * len(ex), "「簡潔に答えて」と足したら：短くなったが、答えが抜けた")
    f.text(40, 70, "質問", size=12.5, anchor="start", weight="bold", color=C.GRAY_D)
    f.text(250, 70, "版1（いつもの）", size=12.5, anchor="start", weight="bold", color=C.TEAL)
    f.text(600, 70, "版2（簡潔に）", size=12.5, anchor="start", weight="bold", color=C.CORAL)
    def wrap(t, n):
        t = re.sub(r" \[[^\]]+\]$", "", t)
        return [t[i:i + n] for i in range(0, len(t), n)][:3]
    for i, e in enumerate(ex):
        y = 84 + 78 * i
        f.rect(30, y, 880, 70, fill=C.WHITE, stroke=C.GRAY, rx=6, sw=1)
        for k, line in enumerate(wrap(e["question"], 15)):
            f.text(42, y + 24 + k * 19, line, size=12.5, anchor="start")
        for k, line in enumerate(wrap(e["v1"], 22)):
            f.text(250, y + 22 + k * 19, line, size=12, anchor="start")
        for k, line in enumerate(wrap(e["v2"], 22)):
            f.text(600, y + 22 + k * 19, line, size=12, anchor="start")
        f.text(566, y + 40, "○", size=18, color=C.TEAL, weight="bold")
        f.text(892, y + 40, "×", size=18, color=C.CORAL, weight="bold")
    f.save(OUT / "eval-concise.svg", "簡潔に答えてと足した版2で悪くなった例。版1は定休日は毎週水曜日ですと正しく答えたが、版2は定休日はありませんと答えた。ほかの例でも、短い文を選んだ結果、答えの数字が抜けた")
    print("011 concise:", [(e["question"], e["v2"]) for e in ex])

    # 数字をどこまで信じるか
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    hs = info["hint"]
    ax = axes[0]
    ax.plot([h["hint"] for h in hs], [h["dev"] for h in hs], "o-", color=C.TEAL, lw=1.8, label="dev（見ながら調整）")
    ax.plot([h["hint"] for h in hs], [h["test"] for h in hs], "s--", color=C.CORAL, lw=1.8, label="test")
    ax.set_xlabel("hint（質問の種類に合わせる強さ）"); ax.set_ylabel("正解率"); ax.set_ylim(0.3, 0.7)
    ax.legend(fontsize=8.5, loc="lower right")
    ax.set_title("dev で上げると、test で下がる", loc="left", fontsize=10.5)
    ns = info["noise"]
    ax = axes[1]
    rng = np.random.default_rng(0)
    for j, (key, col) in enumerate((("dev", C.TEAL), ("test", C.CORAL))):
        vals = [n[key] for n in ns]
        ax.scatter(j + rng.uniform(-0.12, 0.12, len(vals)), vals, color=col, s=36, zorder=3)
        ax.hlines(np.mean(vals), j - 0.25, j + 0.25, color=C.INK, lw=1.5)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["dev（30問）", "test（40問）"])
    ax.set_xlim(-0.6, 1.6); ax.set_ylim(0.3, 0.7); ax.set_ylabel("正解率")
    ax.set_title("同じ版を10回（揺らぎあり）", loc="left", fontsize=10.5)
    ws = info["width"]
    ax = axes[2]
    nn = np.array([w_["n"] for w_ in ws])
    ax.plot(nn, [w_["boot"] for w_ in ws], "o", color=C.TEAL, label="ブートストラップ")
    grid = np.logspace(1, 3, 100)
    ax.plot(grid, 2 * 1.96 * np.sqrt(0.24 / grid), "-", color=C.MUSTARD, lw=1.6, label="式 2×1.96×√(p(1−p)/n)")
    ax.set_xscale("log"); ax.set_xlabel("質問の数"); ax.set_ylabel("95%の範囲の幅")
    ax.legend(fontsize=8.5, loc="upper right")
    ax.set_title("質問を増やすほど、幅は狭くなる（正解率0.6）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "eval-trust.svg")

    # 速さ
    t = info["timing"]
    rows = [("1つずつ", t["one_by_one"]), ("4つ同時", t["workers_4"]), ("8つ同時", t["workers_8"]), ("16つ同時", t["workers_16"]),
            ("8つ同時・2回目（キャッシュ）", t["cache_second"])]
    fig, ax = plt.subplots(figsize=(9, 3.0))
    ax.barh(range(len(rows))[::-1], [r[1] for r in rows], color=[C.GRAY_D, C.TEAL, C.TEAL, C.TEAL, C.MUSTARD], height=0.6)
    ax.set_yticks(range(len(rows))[::-1]); ax.set_yticklabels([r[0] for r in rows])
    ax.set_xscale("log"); ax.set_xlim(0.001, 10)
    for i, (_, v) in enumerate(rows):
        ax.text(v * 1.15, len(rows) - 1 - i, f"{v:.3f} 秒" if v < 0.01 else f"{v:.2f} 秒", va="center", fontsize=9.5)
    ax.set_xlabel("70問に答える時間（秒・対数）")
    ax.set_title("1回0.05秒かかる問い合わせ係で、70問に答える時間", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "eval-speed.svg")
    print("011 timing:", {k: round(v, 3) if isinstance(v, float) else v for k, v in t.items()})


# ---------------------------------------------------------------- 012 拡散モデル
def l012():
    import json

    info = json.loads((ANS / "A01-AIML-012/experiment/diffusion.json").read_text(encoding="utf-8"))
    plt = mpl_setup()
    lim = 2.4

    def pane(ax, pts, color, s=2.5, lim_=1.15):
        p = np.array(pts)
        ax.scatter(p[:, 0], p[:, 1], s=s, color=color, alpha=0.75, linewidths=0)
        ax.set_xlim(-lim_, lim_); ax.set_ylim(-lim_, lim_); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])

    # 雑音を足していく
    labs = np.array(info["forward_labels"])
    fig, axes = plt.subplots(1, 6, figsize=(12, 2.6))
    for ax, (t, pts) in zip(axes, info["forward"].items()):
        p = np.array(pts)
        ax.scatter(p[labs == 0, 0], p[labs == 0, 1], s=2.5, color=C.TEAL, alpha=0.75, linewidths=0)
        ax.scatter(p[labs == 1, 0], p[labs == 1, 1], s=2.5, color=C.CORAL, alpha=0.75, linewidths=0)
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f"t ＝ {t}\n元の点の割合 {info['signal'][t]:.2f}", fontsize=9.5)
    fig.suptitle("雑音を足していく（青：カップ、赤：豆）。最後は、ほとんど雑音だけになる", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    mpl_save(fig, OUT / "diff-forward.svg")

    # 雑音から形へ
    order = ["199", "150", "100", "60", "30", "10", "0"]
    fig, axes = plt.subplots(2, 7, figsize=(12, 3.9))
    for row, (label, col) in enumerate((("0", C.TEAL), ("1", C.CORAL))):
        for ax, t in zip(axes[row], order):
            pane(ax, info["reverse"][label][t], col, lim_=lim if int(t) >= 100 else 1.15)
            if row == 0:
                ax.set_title(f"t ＝ {t}", fontsize=9.5)
        axes[row][0].set_ylabel(["カップ", "豆"][row], fontsize=10)
    fig.suptitle("雑音から形へ：当てた雑音を少しずつ取りのぞく（200回）。t ≥ 100 の図は、広い範囲を見せている", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    mpl_save(fig, OUT / "diff-reverse.svg")

    # 学習が進むと
    ch = info["checks"]
    fig = plt.figure(figsize=(12, 3.6))
    gs = fig.add_gridspec(1, 5, width_ratios=[1.4, 1.4, 1, 1, 1])
    ax = fig.add_subplot(gs[0])
    ax.plot(np.arange(len(info["loss"])) * 200, info["loss"], color=C.TEAL, lw=1.4)
    ax.set_xlabel("学習の回数"); ax.set_ylabel("損失（雑音の当て外れ）"); ax.set_title("損失", loc="left", fontsize=10.5)
    ax = fig.add_subplot(gs[1])
    ax.plot([c["steps"] for c in ch], [c["precision"] for c in ch], "o-", color=C.CORAL, lw=1.6)
    ax.set_xscale("log"); ax.set_xlabel("学習の回数"); ax.set_ylabel("形からの平均距離")
    ax.set_title("作った点と、本物の形の距離", loc="left", fontsize=10.5)
    for k, steps in enumerate((1000, 5000, 40000)):
        a = fig.add_subplot(gs[2 + k])
        c = next(c for c in ch if c["steps"] == steps)
        pane(a, c["sample"], C.TEAL, s=3)
        a.set_title(f"{steps:,}回（{c['precision']:.3f}）", fontsize=9.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "diff-train.svg")

    # ガイダンス
    gd = info["guidance"]
    fig = plt.figure(figsize=(12, 5.4))
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 1.05])
    for k, w in enumerate((0, 1, 3, 5)):
        row = next(r for r in gd if r["w"] == w)
        a = fig.add_subplot(gs[0, k])
        pane(a, row["0"]["sample"], C.TEAL, s=3)
        a.set_title(f"w ＝ {w}", fontsize=10)
    for k, (key, lab) in enumerate((("precision", "precision：作った点 → 形（小さいほど形の上）"), ("coverage", "coverage：形 → 作った点（小さいほど全体を覆う）"))):
        a = fig.add_subplot(gs[1, 2 * k:2 * k + 2])
        for label, col, nm in (("0", C.TEAL, "カップ"), ("1", C.CORAL, "豆")):
            a.plot([r["w"] for r in gd], [r[label][key] for r in gd], "o-", color=col, lw=1.6, label=nm)
        a.set_xlabel("ガイダンスの強さ w"); a.set_ylabel("平均距離"); a.set_title(lab, loc="left", fontsize=10)
        a.legend(fontsize=9)
    fig.suptitle("ガイダンス：ラベルの方へ強く押すと、形はくっきりするが、形の一部に偏る（上はカップ）", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    mpl_save(fig, OUT / "diff-guidance.svg")
    print("012 guidance:", [(r["w"], round(r["0"]["precision"], 4), round(r["0"]["coverage"], 4)) for r in gd])

    # しくみ
    f = Fig(940, 400, "拡散モデル：雑音を当てる練習をして、雑音から少しずつ形を作る")
    f.text(30, 72, "学習", size=15, anchor="start", weight="bold", color=C.TEAL)
    f.box(30, 90, 120, 56, "本物の点 x₀", fill=C.WHITE)
    f.box(30, 160, 120, 56, "雑音 ε", sub="ランダム", fill=C.GRAY, stroke=C.GRAY_D)
    f.box(200, 120, 160, 66, "混ぜる", sub="時刻 t をランダムに選ぶ", fill=C.WHITE)
    f.arrow(150, 118, 200, 140); f.arrow(150, 188, 200, 166)
    f.box(410, 120, 160, 66, "ネット", sub="x_t・t・ラベル → 雑音", fill=C.TEAL_L, stroke=C.TEAL)
    f.arrow(360, 153, 410, 153, label="x_t")
    f.box(620, 120, 140, 66, "当てた雑音 ε̂", fill=C.WHITE)
    f.arrow(570, 153, 620, 153)
    f.note(790, 112, 130, 82, "損失 ＝\n(ε̂ − ε)² の平均\nこれを小さく")
    f.arrow(760, 153, 790, 153)
    f.path("M90,216 L90,232 L690,232 L690,190", stroke=C.GRAY_D, sw=1.4, dash="5 4", marker=C.GRAY_D)
    f.text(390, 248, "答え合わせ：混ぜた雑音そのもの", size=11.5, color=C.GRAY_D)
    f.text(30, 292, "生成", size=15, anchor="start", weight="bold", color=C.CORAL)
    f.box(30, 310, 120, 56, "雑音だけ", sub="t ＝ T−1", fill=C.GRAY, stroke=C.GRAY_D)
    f.box(200, 304, 200, 68, "ネットで雑音を当てて", sub="少しだけ取りのぞく", fill=C.TEAL_L, stroke=C.TEAL)
    f.arrow(150, 338, 200, 338)
    f.curve(400, 320, 400, 356, bend=-40, color=C.CORAL, label="")
    f.text(470, 342, "T 回くり返す", size=12, color=C.CORAL)
    f.box(560, 310, 120, 56, "形の点", sub="t ＝ 0", fill=C.CORAL_L, stroke=C.CORAL)
    f.arrow(520, 338, 560, 338)
    f.note(710, 300, 210, 76, "ガイダンス：\n(1＋w)×ε̂(ラベル) − w×ε̂(指定なし)\nラベルの方へ強く押す")
    f.save(OUT / "diff-how.svg", "拡散モデルのしくみ。学習では、本物の点に時刻tの雑音を混ぜ、ネットに混ぜた雑音を当てさせて、当て外れを小さくする。生成では、雑音だけから始めて、ネットで雑音を当てて少しずつ取りのぞくことをT回くり返す。ガイダンスは、ラベルありとなしの予測を混ぜて、ラベルの方へ強く押す")


def l013():
    import json

    info = json.loads((ANS / "A01-AIML-013/experiment/lora.json").read_text(encoding="utf-8"))
    plt = mpl_setup()
    styles = {"全部（学習率0.0001）": (C.TEAL, "-"), "全部（学習率0.001）": (C.TEAL, "--"),
              "LoRA r＝1": (C.MUSTARD, "-"), "LoRA r＝4": (C.CORAL, "-"), "LoRA r＝16": (C.INK, "-")}
    base = info["base"]

    # しくみ（図解）
    f = Fig(960, 400, "LoRA：大きな重みは固定して、細長い2枚の差分だけを学ぶ")
    f.rect(60, 90, 200, 200, fill=C.GRAY, stroke=C.GRAY_D)
    for k in range(1, 8):
        f.line(60 + 25 * k, 90, 60 + 25 * k, 290, color=C.WHITE, sw=1)
        f.line(60, 90 + 25 * k, 260, 90 + 25 * k, color=C.WHITE, sw=1)
    f.text(160, 180, "W", size=34, weight="bold", color=C.GRAY_D)
    f.text(160, 212, "固定（学習しない）", size=12.5, color=C.INK)
    f.text(160, 316, "128 × 128 ＝ 16,384個", size=12.5, color=C.INK)
    f.text(300, 200, "＋", size=34, weight="bold")
    f.rect(350, 90, 26, 200, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(363, 196, "A", size=18, weight="bold", color=C.CORAL)
    f.text(363, 316, "128 × 4", size=12.5)
    f.text(400, 200, "×", size=26, weight="bold")
    f.rect(425, 177, 200, 26, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(525, 196, "B（はじめは0）", size=13, weight="bold", color=C.CORAL)
    f.text(525, 230, "4 × 128", size=12.5)
    f.text(488, 360, "学習するのは A と B だけ：4 ×（128 ＋ 128）＝ 1,024個（W の 6%）", size=13, color=C.CORAL, weight="bold")
    f.note(680, 84, 250, 96, "B を0から始めるので、\n学習の前は、元のモデルと\nまったく同じ答えになる")
    f.note(680, 200, 250, 96, "学習のあと、W ＋ A×B を\n1枚に足しこめば（合体）、\n答えを出す速さは変わらない", fill=C.TEAL_L, stroke=C.TEAL)
    f.save(OUT / "lora-how.svg", "LoRAのしくみ。128かける128の重みWは固定し、128かける4の行列Aと、4かける128の行列Bの積を足す。学習するのはAとBの1024個だけで、Wの6パーセント。Bを0から始めるので、学習の前は元のモデルと同じ答えになる。学習のあとWにAかけるBを足しこめば、答えを出す速さは変わらない")

    # 学習の進み方
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for m in info["methods"]:
        col, ls = styles[m["name"]]
        h = m["history"]
        st = [r["step"] for r in h]
        axes[0].plot(st, [r["shop"] for r in h], ls, color=col, lw=1.8, label=f"{m['name']}（{m['n']:,}個）")
        axes[1].plot(st, [r["general"] for r in h], ls, color=col, lw=1.8)
    axes[0].axhline(base["shop"], color=C.GRAY_D, ls=":", lw=1.2)
    axes[1].axhline(base["general"], color=C.GRAY_D, ls=":", lw=1.2)
    axes[0].set_title("お店の文章（学習に使っていない6ファイル）の損失", loc="left", fontsize=10.5)
    axes[1].set_title("一般の文章（元のモデルが学んだ種類）の損失", loc="left", fontsize=10.5)
    axes[0].set_ylim(4.0, 6.0); axes[1].set_ylim(3.3, 6.0)
    for ax in axes:
        ax.set_xlabel("お店の文章での学習の回数"); ax.set_ylabel("損失（小さいほど良い）")
    axes[0].text(1500, base["shop"] + 0.04, "学習の前", ha="right", fontsize=9, color=C.GRAY_D)
    axes[1].text(1500, base["general"] + 0.06, "学習の前", ha="right", fontsize=9, color=C.GRAY_D)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=5, fontsize=9, frameon=False)
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    mpl_save(fig, OUT / "lora-curves.svg")

    # 覚えた量と忘れた量
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    for m in info["methods"]:
        col, ls = styles[m["name"]]
        h = m["history"]
        ax.plot([r["shop"] for r in h], [r["general"] for r in h], ls, color=col, lw=1.6, marker="o", ms=2.5, label=m["name"])
    ax.plot([base["shop"]], [base["general"]], "*", color=C.INK, ms=14)
    ax.annotate("学習の前", (base["shop"], base["general"]), (base["shop"] - 0.05, base["general"] - 0.12), fontsize=9.5, ha="right")
    ax.set_xlim(5.45, 4.05); ax.set_ylim(3.3, 5.0)
    ax.set_xlabel("お店の文章の損失（右へ行くほど、お店の文章を覚えた）")
    ax.set_ylabel("一般の文章の損失（上へ行くほど、忘れた）")
    ax.set_title("覚えた量と、忘れた量（右下ほど良い）", loc="left", fontsize=10.5)
    ax.legend(fontsize=8.5, loc="upper left")
    ax = axes[1]
    names = [m["name"] for m in info["methods"]]
    vals = [m["matched"]["4.8"]["general"] - base["general"] for m in info["methods"]]
    bars = ax.barh(range(len(names)), vals, color=[styles[n][0] for n in names])
    for b, v in zip(bars, vals):
        ax.text(v + 0.01, b.get_y() + b.get_height() / 2, f"＋{v:.2f}", va="center", fontsize=9.5)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=9.5); ax.invert_yaxis()
    ax.set_xlim(0, 0.5)
    ax.set_xlabel("一般の文章の損失が、どれだけ増えたか")
    ax.set_title("お店の文章の損失が4.8になった時点で比べる", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "lora-tradeoff.svg")

    # 全部を学習したときの差分は、低いランクか
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.0))
    ax = axes[0]
    names = {1: "1層目（入力 → 中）", 3: "2層目（中 → 中）", 5: "3層目（中 → 出力）"}
    for d, col in zip(info["svd"], (C.TEAL, C.CORAL, C.MUSTARD)):
        s2 = np.array(d["s"]) ** 2
        total = s2[0] / d["energy"]["1"]
        ax.plot(range(1, len(s2) + 1), np.cumsum(s2) / total, color=col, lw=1.8, label=names[d["layer"]])
    ax.set_xlabel("ランク（使う方向の数）"); ax.set_ylabel("差分のうち、表せる割合")
    ax.set_ylim(0, 1.02); ax.axvline(16, color=C.GRAY_D, ls=":", lw=1)
    ax.set_title("全部を学習したときの差分（変化の量）を、少ない方向で表す", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="lower right")
    ax = axes[1]
    tr = info["truncate"]
    rs = [t["r"] for t in tr]
    ax.plot(rs, [t["shop"] for t in tr], "o-", color=C.TEAL, lw=1.8, label="お店の文章")
    ax.axhline(base["shop"], color=C.GRAY_D, ls=":", lw=1.2)
    ax.text(rs[-1], base["shop"] - 0.07, "学習の前 5.37", ha="right", fontsize=9, color=C.GRAY_D)
    ax.axhline(info["full_best"]["shop"], color=C.TEAL, ls=":", lw=1.2)
    ax.text(rs[0], info["full_best"]["shop"] - 0.07, f"差分を全部使う {info['full_best']['shop']:.2f}", ha="left", fontsize=9, color=C.TEAL)
    for t in tr:
        ax.annotate(f"{t['shop']:.2f}", (t["r"], t["shop"]), (0, 7), textcoords="offset points", ha="center", fontsize=9)
    ax.set_xscale("log", base=2); ax.set_xticks(rs); ax.set_xticklabels([str(r) for r in rs])
    ax.set_ylim(4.2, 5.5)
    ax.set_xlabel("差分を、何方向まで残すか"); ax.set_ylabel("お店の文章の損失")
    ax.set_title("差分を少ない方向だけに縮めても、ほとんど効く", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "lora-svd.svg")


if __name__ == "__main__":
    which = sys.argv[1:] or ["003"]
    for w in which:
        globals()[f"l{w}"]()
