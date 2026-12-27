"""00章の図を作る。 python 2-materials/tools/figs/ch00.py"""

import json
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/00-start/img"
EXP = ROOT / "2-materials/answers/advanced/start/A01-START-003/experiment"


def system():
    f = Fig(860, 560, "こもれび珈琲のシステム（上級編の案件）")
    # お客さま
    f.box(30, 70, 150, 64, "お客さま", fill=C.TEAL_L, stroke=C.TEAL, sub="アプリの会員 80万人")
    f.box(30, 160, 150, 64, "120の店舗", fill=C.TEAL_L, stroke=C.TEAL, sub="レジ・キッチンの画面")
    f.box(30, 250, 150, 64, "社員", fill=C.TEAL_L, stroke=C.TEAL, sub="本部・店長")
    # 入り口
    f.box(240, 100, 150, 180, "入り口", fill=C.WHITE, sub="CDN\nロードバランサ\n認証")
    for y in (102, 192, 282):
        f.arrow(180, y, 238, min(max(y, 130), 250))
    # サービス（注文を一番下に置き、イベントの列へまっすぐつなぐ）
    services = [("メニュー・在庫", "毎秒 最大400件", 70), ("会員・ポイント", None, 150),
                ("AIの問い合わせ係", "RAG", 230), ("注文", "毎秒 最大8件", 310)]
    for name, sub, y in services:
        f.box(450, y, 170, 58, name, fill=C.WHITE, stroke=C.TEAL, sub=sub, sw=2)
        f.arrow(390, 190, 448, y + 29, color=C.GRAY_D, sw=1.3)
    # データ
    f.box(680, 68, 150, 62, "キャッシュ", fill=C.MUSTARD_L, stroke=C.MUSTARD, sub="メニュー・在庫")
    f.box(680, 228, 150, 62, "お店の資料", fill=C.MUSTARD_L, stroke=C.MUSTARD, sub="ベクトル検索")
    f.box(680, 308, 150, 62, "注文のDB", fill=C.MUSTARD_L, stroke=C.MUSTARD, sub="主 ＋ レプリカ")
    f.arrow(620, 99, 678, 99)
    f.arrow(620, 259, 678, 259)
    f.arrow(620, 339, 678, 339)
    # イベント
    f.box(450, 420, 170, 54, "イベントの列", fill=C.CORAL_L, stroke=C.CORAL, sub="「注文が入った」など")
    f.arrow(535, 368, 535, 418, color=C.CORAL, label="知らせる", label_pos=0.5, label_dy=4)
    for i, (name, sub) in enumerate([("店舗のレジ", "連携"), ("ポイント", "付与"), ("分析の基盤", "需要の予測")]):
        f.box(680, 392 + i * 52, 150, 44, name, fill=C.WHITE, sub=sub, size=13, sub_size=10.5)
        f.arrow(620, 447, 678, 414 + i * 52, color=C.CORAL, sw=1.4)
    f.note(30, 360, 360, 128, "目標（SLO）\n・注文の成功率 99.9%（1か月）\n・注文のAPIの応答 p99 500ミリ秒以内\n・年に一度の「こもれびの日」は、ふだんの約10倍", size=13)
    f.save(OUT / "system.svg", "こもれび珈琲のシステムの全体図。お客さま・店舗・社員が入り口を通って、注文・メニュー・会員・AIの問い合わせ係のサービスを使い、その奥にデータベース・キャッシュ・イベントの列がある")


def verify_loop():
    f = Fig(760, 400, "AIの仕事を確かめよう：4つの手順")
    cx, cy, r = 380, 225, 125
    steps = [
        ("1. 頼む", "やってほしいことと\n確かめ方を伝える", -90, C.TEAL),
        ("2. 読む", "AIが読んだもの・\n実行したこと・変えたところ", 0, C.TEAL),
        ("3. 測る・試す", "レッスンで学んだ方法で\n自分で確かめる", 90, C.CORAL),
        ("4. 決める", "採用・直させる・やめる\nを理由とともに", 180, C.MUSTARD),
    ]
    pos = []
    for _, _, deg, _ in steps:
        a = math.radians(deg)
        pos.append((cx + r * 1.55 * math.cos(a), cy + r * math.sin(a)))
    for i in range(4):
        (x1, y1), (x2, y2) = pos[i], pos[(i + 1) % 4]
        f.curve(x1 + (x2 - x1) * 0.28, y1 + (y2 - y1) * 0.28, x1 + (x2 - x1) * 0.72, y1 + (y2 - y1) * 0.72,
                bend=-28, color=C.GRAY_D, sw=2)
    for (title, sub, _, color), (x, y) in zip(steps, pos):
        f.box(x - 105, y - 38, 210, 76, title, fill=C.WHITE, stroke=color, sub=sub, sw=2.4, size=15)
    f.circle(cx, cy, 52, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(cx, cy - 4, "AIを", size=14, weight="bold", color=C.TEAL)
    f.text(cx, cy + 16, "確かめる手段", size=12, color=C.TEAL)
    f.save(OUT / "verify-loop.svg", "AIの仕事を確かめる4つの手順の輪。頼む、読む、測る・試す、決める、を順にくり返す")


def figure_kinds():
    f = Fig(860, 300, "上級編の図は4種類")
    kinds = [
        ("イメージ図", "例え・場面の雰囲気", "画像生成AI", C.MUSTARD),
        ("仕組みの図", "構造・数値・名前が\n正確に必要なもの", "SVG（手で設計）", C.TEAL),
        ("測った結果のグラフ", "実際に測った値", "matplotlib", C.CORAL),
        ("流れの図", "順番・やり取り", "Mermaid", C.INK),
    ]
    for i, (name, use, how, color) in enumerate(kinds):
        x = 24 + i * 208
        f.rect(x, 56, 192, 220, fill=C.WHITE, stroke=color, sw=2.2, rx=12)
        # 小さな絵
        if i == 0:
            f.circle(x + 70, 110, 18, fill=C.MUSTARD_L, stroke=C.MUSTARD)
            f.path(f"M{x + 40},{150} l30,-26 l22,18 l18,-14 l38,22", stroke=C.MUSTARD, sw=2.4)
        elif i == 1:
            f.rect(x + 30, 92, 50, 30, fill=C.TEAL_L, stroke=C.TEAL, rx=4)
            f.rect(x + 112, 92, 50, 30, fill=C.TEAL_L, stroke=C.TEAL, rx=4)
            f.arrow(x + 80, 107, x + 110, 107, color=C.TEAL)
            f.grid(x + 46, 132, 5, 1, 20, 18, fills=[[C.TEAL_L, C.WHITE, C.TEAL_L, C.WHITE, C.WHITE]], stroke=C.TEAL)
        elif i == 2:
            for k, h in enumerate([10, 22, 40, 52, 34, 18, 9, 5, 3]):
                f.rect(x + 34 + k * 14, 154 - h, 12, h, fill=C.CORAL_L, stroke=C.CORAL, rx=1, sw=1)
            f.line(x + 30, 155, x + 166, 155, color=C.INK, sw=1.2)
        else:
            f.box(x + 66, 86, 60, 22, "", fill=C.WHITE)
            f.box(x + 66, 128, 60, 22, "", fill=C.WHITE)
            f.arrow(x + 96, 108, x + 96, 126)
        f.text(x + 96, 196, name, size=15, weight="bold", color=color if color != C.MUSTARD else "#9a6a00")
        f.text(x + 96, 218, use, size=12)
        f.text(x + 96, 262, how, size=11.5, color=C.GRAY_D)
    f.save(OUT / "figure-kinds.svg", "上級編の4種類の図。イメージ図は画像生成AI、仕組みの図はSVG、測った結果のグラフはmatplotlib、流れの図はMermaidで作る")


def day_curve():
    """架空の案件の、1日の注文の数（1分ごと）。合計がおよそ6万件になるように作った架空のデータ。"""
    plt = mpl_setup()
    minutes = list(range(6 * 60, 22 * 60))

    def g(t, mu, sd, w):
        return w * math.exp(-0.5 * ((t - mu) / sd) ** 2)

    rng = random.Random(7)
    raw = [(g(t, 8 * 60 + 15, 28, 1.0) + g(t, 12 * 60 + 30, 45, 0.45) + g(t, 15 * 60 + 30, 60, 0.25)
            + (0.12 if 7 * 60 <= t <= 21 * 60 else 0.02)) for t in minutes]
    scale = 60000 / sum(raw)
    per_min = [max(0, v * scale * (1 + rng.gauss(0, 0.08))) for v in raw]
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    hours = [t / 60 for t in minutes]
    ax.fill_between(hours, per_min, color=C.TEAL_L)
    ax.plot(hours, per_min, color=C.TEAL, lw=1.2)
    avg = 60000 / (24 * 60)
    ax.axhline(avg, color=C.CORAL, lw=1.6, ls="--")
    ax.annotate(f"1日の平均：1分に約{avg:.0f}件\n（毎秒 約0.7件）", xy=(19.6, avg), xytext=(19.6, 120), color=C.CORAL,
                ha="center", fontsize=10.5, arrowprops=dict(arrowstyle="->", color=C.CORAL))
    peak = max(per_min)
    ax.annotate(f"朝の山：1分に約{peak:.0f}件\n（平均の約{peak / avg:.0f}倍）", xy=(hours[per_min.index(peak)], peak),
                xytext=(10.2, peak * 0.86), color=C.INK, fontsize=10.5,
                arrowprops=dict(arrowstyle="->", color=C.INK))
    ax.set_xlim(6, 22)
    ax.set_xticks(range(6, 23, 2), [f"{h}時" for h in range(6, 23, 2)])
    ax.set_ylabel("注文の数（1分あたり）")
    ax.set_title("こもれびアプリの1日の注文（架空のデータ）", loc="left", fontsize=12)
    mpl_save(fig, OUT / "day-orders.svg")
    return peak, avg


def measure_figs():
    plt = mpl_setup()
    quiet = json.loads((EXP / "main.json").read_text())
    noisy = json.loads((EXP / "noisy.json").read_text())

    # 1. 静かなとき・裏で重い処理があるときの分布（同じコード）
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.4), sharey=True)
    for ax, (label, xs, color) in zip(axes, [("静かなとき", quiet["before"], C.TEAL),
                                             ("裏で重い処理がときどき動くとき", noisy["before"], C.CORAL)]):
        ms = [x * 1000 for x in xs]
        ax.hist(ms, bins=[9.5 + 0.25 * i for i in range(66)], color=color, alpha=0.75)
        med, mean = statistics.median(ms), statistics.fmean(ms)
        ax.axvline(med, color=C.INK, lw=1.6)
        ax.axvline(mean, color=C.INK, lw=1.4, ls=":")
        ax.text(25.5, 150, f"中央値 {med:.1f}（実線）\n平均　 {mean:.1f}（点線）\np95　 {sorted(ms)[189]:.1f}", fontsize=10,
                ha="right", va="top")
        ax.set_title(label, loc="left", fontsize=11.5)
        ax.set_xlabel("1回の時間（ミリ秒）")
        ax.set_xlim(9.5, 26)
    axes[0].set_ylabel("回数（200回のうち）")
    mpl_save(fig, OUT / "noise-hist.svg")

    # 2. 同じコードを1回ずつ測って比べると
    b, a = noisy["before"], noisy["again"]
    diffs = [(a[i] / b[i] - 1) * 100 for i in range(len(b))]
    qb, qa = quiet["before"], quiet["again"]
    qd = [(qa[i] / qb[i] - 1) * 100 for i in range(len(qb))]
    fig, ax = plt.subplots(figsize=(9.0, 3.2))
    rng = random.Random(3)
    ax.scatter(qd, [1 + rng.uniform(-0.18, 0.18) for _ in qd], s=12, color=C.TEAL, alpha=0.7)
    ax.scatter(diffs, [0 + rng.uniform(-0.18, 0.18) for _ in diffs], s=12, color=C.CORAL, alpha=0.7)
    ax.axvspan(-200, -10, color=C.TEAL_L, alpha=0.5)
    ax.axvline(0, color=C.INK, lw=1)
    faster = sum(x <= -10 for x in diffs)
    ax.text(-48, 0.42, f"「10%以上速くなった」\nように見えた：{faster}回", fontsize=10.5, color=C.INK)
    ax.set_yticks([0, 1], ["裏で重い処理\nがあるとき", "静かなとき"])
    ax.set_xlim(-55, 120)
    ax.set_xlabel("2回目 ÷ 1回目 − 1（%）　左ほど「速くなった」ように見える")
    ax.set_title("まったく同じコードを、1回ずつ測って比べた200組", loc="left", fontsize=11.5)
    ax.grid(axis="y", visible=False)
    mpl_save(fig, OUT / "single-shot.svg")

    # 3. ブートストラップの分布
    sys.path.insert(0, str(EXP.parent))
    from compare import bootstrap_ratio  # noqa: E402

    def boot(before, after, rounds=2000, seed=0):
        r = random.Random(seed)
        return [statistics.median(r.choices(after, k=len(after))) / statistics.median(r.choices(before, k=len(before)))
                for _ in range(rounds)]

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.2))
    cases = [("静かなとき：山田さんの変更", quiet["before"], quiet["small"], C.TEAL),
             ("裏で重い処理があるとき：同じコード", noisy["before"], noisy["again"], C.CORAL)]
    results = {}
    for ax, (label, before, after, color) in zip(axes, cases):
        rs = boot(before, after)
        lo, hi = bootstrap_ratio(before, after)
        results[label] = (lo, hi)
        ax.hist(rs, bins=40, color=color, alpha=0.75)
        ax.axvspan(lo, hi, color=C.MUSTARD_L, alpha=0.6, zorder=0)
        ax.axvline(1.0, color=C.INK, lw=1.6)
        ax.text(1.0, ax.get_ylim()[1] * 0.95, " 1.0（差なし）", fontsize=10, va="top")
        ax.set_title(label, loc="left", fontsize=11)
        ax.set_xlabel(f"中央値の比（95%の区間 {lo:.3f}〜{hi:.3f}）")
        ax.set_yticks([])
    axes[0].set_xlim(0.982, 1.004)
    mpl_save(fig, OUT / "bootstrap.svg")
    return {"faster10": faster, "min": min(diffs), "max": max(diffs), "boot": results}


def noise_sources():
    f = Fig(860, 330, "1回の「測る」に混ざるもの")
    f.rect(40, 150, 780, 46, fill=C.TEAL_L, stroke=C.TEAL, rx=6)
    f.text(430, 179, "測りたいもの：関数そのものの仕事", size=14, weight="bold", color=C.TEAL)
    items = [
        (80, "ほかのプログラム", "ブラウザ・更新・\n裏の処理がCPUを取る", C.CORAL),
        (250, "CPUの速さの変化", "熱・省電力で\n速さ（周波数）が変わる", C.CORAL),
        (420, "温まる前・後", "キャッシュ・ファイル・\nPythonの最適化", C.MUSTARD),
        (590, "ごみ集め（GC）", "ときどき、まとめて\nメモリを片付ける", C.MUSTARD),
        (760, "時計の細かさ", "短すぎる処理は\n時計で測りきれない", C.GRAY_D),
    ]
    for x, name, sub, color in items:
        f.box(x - 78, 230, 156, 78, name, fill=C.WHITE, stroke=color, sub=sub, sw=2, size=13.5)
        f.arrow(x, 228, x, 200, color=color)
    f.text(430, 80, "測った時間 ＝ 関数の仕事 ＋ いろいろな「雑音」", size=16, weight="bold")
    f.text(430, 112, "雑音は毎回ちがう → 1回では、どちらが速いか分からない", size=13, color=C.GRAY_D)
    f.save(OUT / "noise-sources.svg", "1回の測定には、関数の仕事のほかに、ほかのプログラム・CPUの速さの変化・温まる前後・ごみ集め・時計の細かさという雑音が混ざる")


def env_layers():
    f = Fig(860, 350, "上級編の道具：あなたのパソコンの上に、2つの「同じ環境」")
    f.note(250, 50, 360, 30, "どちらも「設定ファイル」から、だれでも同じ形に作れる", size=12)
    f.rect(30, 274, 800, 56, fill=C.GRAY, stroke=C.GRAY_D, rx=8)
    f.text(430, 308, "あなたのパソコン（macOS ／ Linux ／ Windows＋WSL2）", size=14, weight="bold")
    f.box(40, 96, 380, 156, "", fill=C.WHITE, stroke=C.TEAL, sw=2)
    f.text(230, 124, "ふだんの作業", size=15, weight="bold", color=C.TEAL)
    f.text(230, 152, "Python 3.14 ＋ .venv ・ Git ・ VS Code\nClaude Code ・ Cコンパイラ", size=13)
    f.text(230, 222, "作業フォルダ 1-workspace で書く・測る", size=12, color=C.GRAY_D)
    f.box(440, 96, 380, 156, "", fill=C.WHITE, stroke=C.CORAL, sw=2)
    f.text(630, 124, "Linuxの実験室（Docker）", size=15, weight="bold", color=C.CORAL)
    f.text(630, 152, "uitho-lab のイメージ\nstrace・tcpdump・tc・gcc など", size=13)
    f.text(630, 222, "02章・03章・08章で、Linuxの中身を観察", size=12, color=C.GRAY_D)
    f.arrow(230, 272, 230, 254, color=C.TEAL)
    f.arrow(630, 272, 630, 254, color=C.CORAL)
    f.save(OUT / "env-layers.svg", "上級編の道具の全体。パソコンの上に、ふだんの作業の環境と、Dockerで動かすLinuxの実験室の2つがある")


def bench_flow():
    f = Fig(860, 360, "bench.py がすること")
    # 空回し
    f.text(60, 78, "1. 空回し（warmup=3）", size=13, weight="bold", anchor="start")
    for i in range(3):
        f.box(60 + i * 62, 90, 54, 40, "捨てる", fill=C.GRAY, stroke=C.GRAY_D, size=11, weight="normal")
    # 測る
    f.text(280, 78, "2. 1回ずつ測る（repeat=8）", size=13, weight="bold", anchor="start")
    times = [10.4, 10.2, 13.9, 10.1, 10.3, 10.2, 18.6, 10.2]
    for i, t in enumerate(times):
        bad = t > 12
        f.box(280 + i * 66, 90, 58, 40, f"{t}", fill=C.CORAL_L if bad else C.TEAL_L,
              stroke=C.CORAL if bad else C.TEAL, size=12, mono=True)
    f.text(560, 152, "ミリ秒（例）。ときどき雑音で遅い回が混ざる", size=11.5, color=C.GRAY_D)
    # 並べる
    f.text(60, 200, "3. 小さい順に並べて、位置で読む", size=13, weight="bold", anchor="start")
    xs = sorted(times)
    for i, t in enumerate(xs):
        bad = t > 12
        f.box(60 + i * 66, 214, 58, 40, f"{t}", fill=C.CORAL_L if bad else C.WHITE,
              stroke=C.CORAL if bad else C.INK, size=12, mono=True)
    # 中央値：位置 (8-1)*0.5 = 3.5 → 4番目と5番目の間
    mx = 60 + 3.5 * 66 + 29
    f.arrow(mx, 300, mx, 258, color=C.TEAL)
    f.text(mx, 320, "中央値：位置3.5（10.2と10.3の間）＝10.25", size=12, color=C.TEAL, weight="bold")
    px = 60 + 6.65 * 66 + 29
    f.arrow(px, 284, px, 258, color=C.CORAL)
    f.text(px + 10, 298, "p95：位置6.65", size=12, color=C.CORAL, weight="bold", anchor="start")
    f.note(640, 196, 200, 92, "平均は 11.74\n遅い2回に引っぱられて\n中央値より大きい", size=12)
    f.save(OUT / "bench-flow.svg", "bench.py の処理。空回しの3回は捨て、8回測った時間を小さい順に並べ、真ん中の位置から中央値、95%の位置からp95を読む")


def devcontainer():
    f = Fig(860, 400, "Dev Container：コンテナの中で開発し、パソコンの Docker を借りる")
    f.rect(30, 330, 800, 50, fill=C.GRAY, stroke=C.GRAY_D, rx=8)
    f.text(430, 360, "あなたのパソコンの Docker（エンジン）", size=14, weight="bold")
    f.box(40, 80, 250, 120, "devcontainer.json", fill=C.WHITE, stroke=C.INK, mono=True, size=13,
          sub="image・features・postCreateCommand")
    f.arrow(292, 140, 338, 140, color=C.INK)
    f.text(315, 128, "作る", size=11.5, color=C.GRAY_D)
    f.box(340, 70, 250, 240, "", fill=C.TEAL_L, stroke=C.TEAL, sw=2)
    f.text(465, 96, "開発用のコンテナ", size=14, weight="bold", color=C.TEAL)
    f.text(465, 130, "Python 3.14・Git\nVS Code（中で動く）\n1-workspace を見せる", size=12.5)
    f.box(365, 210, 200, 70, "docker の命令", fill=C.WHITE, stroke=C.TEAL, size=12.5,
          sub="docker-outside-of-docker")
    f.box(620, 70, 200, 240, "", fill=C.CORAL_L, stroke=C.CORAL, sw=2)
    f.text(720, 96, "パソコンの Docker が\n動かすコンテナ", size=13, weight="bold", color=C.CORAL)
    f.box(640, 150, 160, 48, "uitho-lab", fill=C.WHITE, stroke=C.CORAL, size=12.5, mono=True)
    f.box(640, 214, 160, 48, "postgres など", fill=C.WHITE, stroke=C.CORAL, size=12.5)
    f.arrow(465, 282, 465, 328, color=C.TEAL)
    f.text(475, 324, "頼む", size=11.5, color=C.TEAL, anchor="start")
    f.arrow(720, 328, 720, 312, color=C.CORAL)
    f.text(730, 326, "動かす", size=11.5, color=C.CORAL, anchor="start")
    f.note(40, 220, 250, 90, "実験のコンテナは、開発用の\nコンテナの「中」ではなく、\nパソコンの上に「横並び」で動く", size=11.5)
    f.save(OUT / "devcontainer.svg", "devcontainer.jsonから開発用のコンテナを作る。中で打ったdockerの命令はパソコンのDockerが受け、実験のコンテナを横に並べて動かす")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["devcontainer"]:
        devcontainer()
        sys.exit()
    bench_flow()
    system()
    verify_loop()
    figure_kinds()
    noise_sources()
    env_layers()
    devcontainer()
    peak, avg = day_curve()
    info = measure_figs()
    print(f"day: peak {peak:.0f}/min avg {avg:.1f}/min ratio {peak / avg:.1f}")
    print(info)
