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


# ---------------------------------------------------------------- 002 キャッシュの上級
def l002():
    h = json.loads((ANS / "A01-ARCH-002/experiment/herd.json").read_text(encoding="utf-8"))
    wr = json.loads((ANS / "A01-ARCH-002/experiment/writes.json").read_text(encoding="utf-8"))

    # 1. 人気のキーが切れた瞬間
    plt = mpl_setup()
    modes = list(h["herd"])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    q = [h["herd"][m]["queries"] for m in modes]
    ax.bar(modes, q, color=[C.CORAL, C.TEAL, C.TEAL])
    for i, v in enumerate(q):
        ax.text(i, v + 6, str(v), ha="center", fontsize=10)
    ax.set_ylabel("DB への読み込み（回）")
    ax.set_title("300 人が同時に来たとき", loc="left", fontsize=10.5)
    p99 = [h["herd"][m]["p99"] for m in modes]
    p50 = [h["herd"][m]["p50"] for m in modes]
    x = range(len(modes))
    ax2.bar([i - 0.18 for i in x], p50, width=0.36, color=C.TEAL_L, edgecolor=C.TEAL, label="p50")
    ax2.bar([i + 0.18 for i in x], p99, width=0.36, color=C.CORAL, label="p99")
    for i in x:
        ax2.text(i + 0.18, p99[i] + 60, f"{p99[i]:.0f}", ha="center", fontsize=9)
        ax2.text(i - 0.18, p50[i] + 60, f"{p50[i]:.0f}", ha="center", fontsize=9)
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(modes)
    ax2.set_ylabel("待った時間（ms）")
    ax2.set_title("DB は接続 4 本・1 回 40 ms", loc="left", fontsize=10.5)
    ax2.legend(fontsize=9, frameon=False)
    fig.tight_layout()
    mpl_save(fig, OUT / "cache-herd.svg")

    # 2. 期限のずれ
    fig, ax = plt.subplots(figsize=(10, 3.2))
    for name, col in (("ずらさない", C.CORAL), ("±10% ずらす", C.TEAL)):
        v = h["jitter"][name]
        ax.plot(range(len(v)), v, color=col, linewidth=1, label=f"{name}（いちばん多い秒 {max(v)} 回）")
    ax.set_yscale("log")
    ax.set_xlabel("秒（1,000 個のキーを 0 秒に入れ、期限 300 秒）")
    ax.set_ylabel("1 秒の読み込み（対数）")
    ax.legend(fontsize=9, frameon=False)
    fig.tight_layout()
    mpl_save(fig, OUT / "cache-jitter.svg")

    # 3. 書きこみの順番
    cs = wr["cases"]
    f = Fig(1000, 400, "キャッシュに古い値が残る並び方（読む人 R と書く人 W）")
    lanes = {"R": 90, "W": 170}
    f.text(40, 100, "読む人", size=12, weight="bold", anchor="start")
    f.text(40, 180, "書く人", size=12, weight="bold", anchor="start")
    steps = [("R", "R1 キャッシュになし"), ("R", "R2 DB を読む（v1）"), ("W", "W1 DB を v2 に"), ("W", "W2 キャッシュを消す"),
             ("R", "R3 v1 を入れる")]
    for i, (who, label) in enumerate(steps):
        x = 130 + i * 168
        bad = i == 4
        f.box(x, lanes[who] - 20, 158, 40, label, fill=C.CORAL_L if bad else C.WHITE, stroke=C.CORAL if bad else C.GRAY_D, size=11)
    f.line(130, 225, 970, 225, color=C.GRAY_D)
    f.text(970, 242, "時間 →", size=10, anchor="end", color=C.GRAY_D)
    a, b = cs["読む人と書く人"], cs["書く人 2 人"]
    rows = [("新しい値を入れる（set）", len(a["set"]), a["total"], len(b["set"]), b["total"]),
            ("消す（delete）", len(a["delete"]), a["total"], len(b["delete"]), b["total"]),
            ("版が新しいときだけ入れる", len(a["versioned"]), a["total"], len(b["versioned"]), b["total"])]
    f.text(130, 272, "やり方", size=11, weight="bold", anchor="start")
    f.text(560, 272, "読む人と書く人", size=11, weight="bold")
    f.text(800, 272, "書く人 2 人", size=11, weight="bold")
    for i, (n, x1, t1, x2, t2) in enumerate(rows):
        y = 300 + i * 28
        f.text(130, y, n, size=11, anchor="start")
        f.text(560, y, f"{x1} / {t1} 通り", size=11, color=C.CORAL if x1 else C.TEAL)
        f.text(800, y, f"{x2} / {t2} 通り", size=11, color=C.CORAL if x2 else C.TEAL)
    f.save(OUT / "cache-race.svg", "読む人がDBの古い値を読んだあと、書く人がDBを直してキャッシュを消し、最後に読む人が古い値を入れると残る。書く人が2人いると、新しい値を入れるやり方でも6通り中2通りで古い値が残った")


# ---------------------------------------------------------------- 003 キューの上級
def l003():
    od = json.loads((ANS / "A01-ARCH-003/experiment/orders.json").read_text(encoding="utf-8"))
    rt = json.loads((ANS / "A01-ARCH-003/experiment/retry.json").read_text(encoding="utf-8"))

    # 1. 注文の結果
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(10, 3.8))
    names = [r["name"].replace(" ＋ ", "\n＋ ") for r in od]
    keys = [("wrong_final", "最後の状態が違う注文", C.CORAL), ("out_of_order", "順番が入れかわった注文", C.MUSTARD),
            ("double_points", "ポイントが二重の注文", C.TEAL)]
    for k, (key, label, col) in enumerate(keys):
        xs = [i + (k - 1) * 0.25 for i in range(len(od))]
        vals = [r[key] for r in od]
        ax.bar(xs, vals, width=0.25, color=col, label=label)
        for x_, v in zip(xs, vals):
            ax.text(x_, v + 0.3, str(v), ha="center", fontsize=9)
    for i, r in enumerate(od):
        ax.text(i, 18.5, f"壊れたものを {r['bad_tries']} 回試した" + ("（DLQ へ）" if r["dlq"] else ""), ha="center", fontsize=8.5,
                color=C.GRAY_D)
    ax.set_xticks(range(len(od)))
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylim(0, 20)
    ax.set_ylabel("100 件の注文のうち")
    ax.legend(fontsize=9, frameon=False, loc="upper right", bbox_to_anchor=(1, 0.92))
    fig.tight_layout()
    mpl_save(fig, OUT / "queue-orders.svg")

    # 2. 再試行
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    for ax, (name, r), col in zip(axes, rt.items(), (C.CORAL, C.MUSTARD, C.TEAL)):
        v = r["per_tick"][:300]
        ax.bar([i / 10 for i in range(len(v))], v, width=0.1, color=col)
        ax.set_yscale("log")
        sub = f"{r['done_at']} 秒で全員終わる" if not r["left"] else f"600 秒で {r['left']} 人残る"
        ax.set_title(f"{name}\n呼び出し {r['calls']:,} 回・{sub}", loc="left", fontsize=9.5)
        ax.set_xlabel("秒（最初の 30 秒）")
    axes[0].set_ylabel("0.1 秒の呼び出し（対数）")
    fig.tight_layout()
    mpl_save(fig, OUT / "queue-retry.svg")

    # 3. しくみ
    f = Fig(1000, 380, "受け取る → 処理する → 消す。消すまでは、見えない時間のあと、もう一度届く")
    f.box(30, 70, 200, 70, "キュー", fill=C.TEAL_L, stroke=C.TEAL, size=14, sub="FIFO：注文ごとに 1 つずつ")
    f.box(330, 70, 200, 70, "受け手（4 人）", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="処理してから消す")
    f.box(640, 70, 160, 70, "処理した記録", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="同じ ID は 2 回しない")
    f.arrow(230, 95, 330, 95, label="受け取る", label_size=10.5)
    f.arrow(530, 105, 640, 105)
    f.arrow(330, 125, 230, 125, label="消す（receipt）", label_size=10.5)
    f.box(30, 200, 200, 60, "見えない時間が切れる", fill=C.CORAL_L, stroke=C.CORAL, size=12, sub="消す前に落ちたら、もう一度")
    f.arrow(130, 200, 130, 142, color=C.CORAL)
    f.box(330, 200, 200, 60, "3 回受け取っても失敗", fill=C.CORAL_L, stroke=C.CORAL, size=12, sub="壊れたメッセージ")
    f.box(640, 200, 160, 60, "DLQ", fill=C.WHITE, stroke=C.CORAL, size=14, sub="人が調べる")
    f.arrow(530, 230, 640, 230, color=C.CORAL)
    f.note(30, 290, 940, 60, "ふつうのキューは「少なくとも 1 回」届け、順番は努力目標。FIFO は送る側の重複を捨てるが、\n受け手が消す前に落ちれば、もう一度届く。だから受け手は、同じものを 2 回処理しないように作る", size=11.5)
    f.save(OUT / "queue-flow.svg", "受け手はキューから受け取り、処理してから消す。消す前に落ちると見えない時間のあとにもう一度届き、3回失敗したものはDLQへ移す。受け手は処理した記録を見て、同じものを2回処理しない")


# ---------------------------------------------------------------- 004 Saga
def l004():
    d = json.loads((ANS / "A01-ARCH-004/experiment/saga.json").read_text(encoding="utf-8"))

    # 1. 進むと戻る
    f = Fig(1000, 330, "Saga：それぞれのサービスの小さなトランザクションを順に進め、失敗したら逆順に取り消す")
    names = [("注文を作る", "取り消し"), ("在庫を取り置く", "戻す"), ("お金を引く", "返金"), ("配達を決める", "")]
    for i, (n, c) in enumerate(names):
        x = 30 + i * 240
        bad = i == 3
        f.box(x, 70, 190, 60, n, fill=C.CORAL_L if bad else C.TEAL_L, stroke=C.CORAL if bad else C.TEAL, size=13,
              sub="配達の枠がない" if bad else "成功")
        if i < 3:
            f.arrow(x + 190, 100, x + 240, 100)
            f.box(x, 200, 190, 50, c, fill=C.WHITE, stroke=C.MUSTARD, size=12.5, sub="取り消しの処理")
    f.arrow(845, 132, 700, 215, color=C.CORAL)
    for i in range(2, 0, -1):
        x = 30 + i * 240
        f.arrow(x, 225, x - 50, 225, color=C.MUSTARD)
    f.text(510, 175, "← 失敗したら、終わった手順を逆順に取り消す（返金 → 戻す → 取り消し）", size=11.5, color=C.MUSTARD)
    f.note(30, 268, 940, 40, "取り消しも失敗する。だから再試行し、それでもだめなら「人が直す」に回す。記録を残し、進め役が落ちても続きができるようにする", size=11)
    f.save(OUT / "saga-steps.svg", "注文・在庫・お金・配達の順に進め、配達で失敗したら、返金・在庫を戻す・注文の取り消しを逆順に行う")

    # 2. 結果
    plt = mpl_setup()
    runs = d["runs"]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    keys = [("bad", "終わりの形が正しくない", C.CORAL), ("double", "二重に引いた", C.MUSTARD),
            ("charged_no_order", "確定していないのにお金だけ", C.TEAL)]
    for k, (key, label, col) in enumerate(keys):
        xs = [i + (k - 1) * 0.25 for i in range(len(runs))]
        vals = [r[key] for r in runs]
        ax.bar(xs, vals, width=0.25, color=col, label=label)
        for x_, v in zip(xs, vals):
            ax.text(x_, v + 2, str(v), ha="center", fontsize=9)
    ax.set_xticks(range(len(runs)))
    ax.set_xticklabels([r["name"].replace("（", "\n（") for r in runs], fontsize=9.5)
    ax.set_ylabel("1,000 件の注文のうち")
    ax.legend(fontsize=9, frameon=False)
    fig.tight_layout()
    mpl_save(fig, OUT / "saga-results.svg")

    # 3. 進め役が落ちる
    a, b = d["crash_nolog"], d["crash_log"]
    f = Fig(1000, 330, "進め役が途中で落ちたら？（100 件の注文で、どこかの手順のあとに落とす）")
    f.box(30, 70, 440, 100, "記録なし（メモリーだけ）", fill=C.CORAL_L, stroke=C.CORAL, size=14,
          sub=f"形が正しくない {a['bad']} 件・お金だけ引いた {a['money']} 件")
    f.box(530, 70, 440, 100, "記録あり ＋ 立て直し", fill=C.TEAL_L, stroke=C.TEAL, size=14,
          sub=f"終わっていなかった {b['unfinished']} 件を取り消し → 正しくない {b['bad']} 件")
    lines = ['{"saga": 7, "event": "start", "step": "お金を引く"}', '{"saga": 7, "event": "done", "step": "お金を引く"}',
             '{"saga": 7, "event": "start", "step": "配達を決める"}', "（ここで落ちた。end がない）"]
    f.rect(530, 190, 440, 110, fill=C.WHITE, stroke=C.GRAY_D, rx=6)
    for i, t in enumerate(lines):
        f.text(545, 212 + i * 24, t, size=10.5, anchor="start", mono=True, color=C.CORAL if i == 3 else C.INK)
    f.note(30, 190, 440, 110, "記録を読み、end のない Saga を探す。\n「始めた」手順は、終わったか分からないので\n取り消しの対象に入れる。\nだから取り消しは、やっていなければ何もしないように作る", size=11.5)
    f.save(OUT / "saga-crash.svg", "記録なしでは100件中70件の形が正しくなく、40件でお金だけ引かれた。記録を残し、endのない88件を立て直しで取り消すと、正しくない注文は0件になった")


# ---------------------------------------------------------------- 005 時計と CAP 定理
def l005():
    ck = json.loads((ANS / "A01-ARCH-005/experiment/clocks.json").read_text(encoding="utf-8"))
    cp = json.loads((ANS / "A01-ARCH-005/experiment/cap.json").read_text(encoding="utf-8"))

    # 1. 時計のずれ
    f = Fig(1000, 380, "B の時計が 300 ミリ秒遅れていると、あとから書いたのに「古い」と判断される")
    f.text(40, 105, "店 A", size=13, weight="bold", anchor="start")
    f.text(40, 205, "店 B", size=13, weight="bold", anchor="start")
    f.line(110, 100, 960, 100, color=C.GRAY_D)
    f.line(110, 200, 960, 200, color=C.GRAY_D)
    f.box(200, 70, 220, 60, "在庫を 3 に", fill=C.WHITE, stroke=C.GRAY_D, size=12, sub="壁 12:00:00.000・ランポート 5")
    f.arrow(420, 115, 560, 185, label="50 ms で届く", label_size=10)
    f.box(560, 170, 260, 60, "それを見て在庫を 2 に", fill=C.CORAL_L, stroke=C.CORAL, size=12,
          sub="壁 11:59:59.800・ランポート 6")
    f.text(690, 255, "壁の時計では A のほうが新しい → B の書きこみを捨てる", size=11, color=C.CORAL)
    f.text(690, 278, "ランポート時計では 5 < 6 → B が新しい（正しい）", size=11, color=C.TEAL)
    f.note(40, 300, 920, 60, f"となりあう {ck['pairs']} 組のうち、あとが前を見ていたのは {ck['causal']} 組。壁の時計は {ck['wall_wrong']} 組で順番を間違え、"
           f"ランポート時計は {ck['lamport_wrong']} 組。\nどちらも相手を見ていない「同時」の {ck['concurrent']} 組は、ベクトル時計なら「同時」と分かる", size=11.5)
    f.save(OUT / "clock-skew.svg", "店Bの時計が300ミリ秒遅れていると、Aの書きこみを見てから書いたBの書きこみが古いと判断され、412組のうち121組で順番を間違えた。ランポート時計では0組だった")

    # 2. 分断の間の売れ方
    plt = mpl_setup()
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    sys.path.insert(0, str(ANS / "A01-ARCH-005"))
    import cap as capmod  # noqa: E402
    req = [tuple(r) for r in cp["requests"]]
    for ax, mode in zip(axes, ("CP", "AP")):
        for store, col in (("A", C.TEAL), ("B", C.MUSTARD), ("C", C.CORAL)):
            xs, ys = [0], [0]
            for k in range(1, len(req) + 1):
                r = capmod.simulate(mode, req[:k], 50, (2, 12, {"C"}))
                xs.append(req[k - 1][0])
                ys.append(r["by_store"][store])
            ax.step(xs, ys, where="post", color=col, label=f"店 {store}")
        tot = cp["runs"][f"{mode}・分断あり"]
        ax.axvspan(2, 12, color=C.GRAY, alpha=0.15)
        ax.text(7, 36, "C が切り離された", ha="center", fontsize=9, color=C.GRAY_D)
        ax.set_title(f"{mode}：売った {tot['sold']}・売りすぎ {tot['oversold']}・断った {tot['unavailable']}", loc="left", fontsize=10.5)
        ax.set_xlabel("秒")
        ax.legend(fontsize=9, frameon=False, loc="upper left")
    axes[0].set_ylabel("店ごとに売った数（在庫は全部で 50）")
    fig.tight_layout()
    mpl_save(fig, OUT / "cap-sales.svg")

    # 3. 分断がないときの速さ
    lat = cp["latency"]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    names = list(lat)
    x = range(len(names))
    a = [lat[n]["CP"] for n in names]
    b = [lat[n]["AP"] for n in names]
    ax.barh([i + 0.2 for i in x], a, height=0.4, color=C.CORAL, label="CP（過半数を待つ）")
    ax.barh([i - 0.2 for i in x], b, height=0.4, color=C.TEAL, label="AP（自分だけ書く）")
    for i in x:
        ax.text(a[i] + 1, i + 0.2, f"{a[i]:.0f} ms", va="center", fontsize=9)
        ax.text(b[i] + 1, i - 0.2, f"{b[i]:.0f} ms", va="center", fontsize=9)
    ax.set_yticks(list(x))
    ax.set_yticklabels(names, fontsize=9)
    ax.set_xlabel("1 回の書きこみ（往復の時間は仮に置いた値）")
    ax.legend(fontsize=9, frameon=False, loc="lower right")
    fig.tight_layout()
    mpl_save(fig, OUT / "cap-latency.svg")


# ---------------------------------------------------------------- 006 Raft
def l006():
    d = json.loads((ANS / "A01-ARCH-006/experiment/raft.json").read_text(encoding="utf-8"))

    # 1. 選挙の時間
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    r = d["150〜300 ms でばらばら"]["times"]
    ax.hist(r, bins=30, color=C.TEAL)
    fixed = d["全員 150 ms"]
    ax.set_title(f"はじめのリーダー（150〜300 ms でばらばら・200 回）\n全員 150 ms だと {fixed['none']} 回とも 3 秒で決まらない",
                 loc="left", fontsize=10)
    ax.set_xlabel("リーダーが決まった時刻（ms）")
    ax.set_ylabel("回数")
    g = d["failover"]
    ax2.hist(g, bins=30, color=C.CORAL)
    ax2.set_title(f"リーダーを止めてから次が決まるまで（200 回）\np50 {pct(g, 50):.0f} ms・p99 {pct(g, 99):.0f} ms", loc="left", fontsize=10)
    ax2.set_xlabel("ms")
    fig.tight_layout()
    mpl_save(fig, OUT / "raft-election.svg")

    # 2. ログの確かめ
    f = Fig(1000, 360, "AppendEntries：「直前の項目が同じか」を確かめてから書く。食い違いは捨てる")
    def row(y, label, terms, hl=None, col=C.WHITE):
        f.text(40, y + 22, label, size=12, weight="bold", anchor="start")
        for i, t in enumerate(terms):
            x = 190 + i * 70
            fill = C.CORAL_L if hl and i in hl else col
            f.box(x, y, 60, 40, str(t), fill=fill, stroke=C.GRAY_D, size=13)
            f.text(x + 30, y - 6, f"{i + 1}", size=9, color=C.GRAY_D)
    row(70, "リーダー（term 3）", [1, 1, 3, 3], col=C.TEAL_L)
    row(150, "フォロワー", [1, 1, 2, 2, 2], hl={2, 3, 4})
    f.arrow(290, 112, 290, 148, color=C.TEAL)
    f.text(480, 132, "リーダーが送る：prev = 2 番（term 1）、続きは [3, 3]", size=10.5, anchor="start", color=C.TEAL)
    f.text(560, 172, "→ 2 番は term 1 で同じ。3 番から食い違う（2 ≠ 3）ので、3〜5 番を捨てて書く", size=11, anchor="start", color=C.CORAL)
    row(230, "書いたあと", [1, 1, 3, 3], col=C.TEAL_L)
    f.note(40, 290, 920, 50, "確定（commit）は、過半数が持っていて、しかも今の term の項目だけ。前の term の項目は、数だけでは確定しない", size=11.5)
    f.save(OUT / "raft-log.svg", "リーダーは直前の2番がterm 1であることを伝え、フォロワーは同じことを確かめてから書く。3番から食い違うので、フォロワーは3から5番を捨ててリーダーと同じログにする")

    # 3. でたらめに壊す
    ch = d["chaos"]
    f = Fig(1000, 300, "分断と停止をでたらめに起こす（100 回・各 7 秒）")
    a, b = ch["正しい投票"], ch["ログを確かめない投票"]
    f.box(30, 70, 440, 100, "正しい投票（ログが新しい候補だけ）", fill=C.TEAL_L, stroke=C.TEAL, size=13.5,
          sub=f"確定した注文が書きかわった回 {a['runs_bad']}/100・選挙の安全の違反 {a['election']}")
    f.box(530, 70, 440, 100, "ログを確かめない投票", fill=C.CORAL_L, stroke=C.CORAL, size=13.5,
          sub=f"確定した注文が書きかわった回 {b['runs_bad']}/100")
    f.note(30, 190, 940, 84, "確かめないと：ある注文が過半数に届いて確定する → リーダーが止まる → その注文を持っていない台が先に選挙を始め、\n"
           "確かめない投票で過半数を集めてリーダーになる → 自分のログでほかの台を上書きする → 確定したはずの注文が消える。\n"
           "正しい投票では、確定した注文を持つ台が過半数にいるので、持っていない台は過半数の票を集められない", size=11.5)
    f.save(OUT / "raft-chaos.svg", "正しい投票では100回とも確定した注文は変わらなかった。ログを確かめない投票では100回中92回で、確定した注文が書きかわった")


# ---------------------------------------------------------------- 007 レート制限
def l007():
    d = json.loads((ANS / "A01-ARCH-007/experiment/limits.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(ANS / "A01-ARCH-007"))
    import ratelimit

    # 1. 区切りの前後
    plt = mpl_setup()
    times = [59.0 + i * 0.01 for i in range(201)]
    fw, tb = ratelimit.FixedWindow(100, 60), ratelimit.TokenBucket(100 / 60, 100)
    a = [t for t in times if fw.allow(t)]
    b = [t for t in times if tb.allow(t)]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.step(a, range(1, len(a) + 1), where="post", color=C.CORAL, lw=2.4, label=f"固定ウィンドウ（{len(a)} 回）")
    ax.step(b, range(1, len(b) + 1), where="post", color=C.TEAL, lw=2.4, label=f"トークンバケット（{len(b)} 回）")
    ax.axvline(60, color=C.GRAY_D, ls="--", lw=1)
    ax.text(60.02, 10, "1 分の区切り", color=C.GRAY_D, fontsize=10)
    ax.set_xlabel("時刻（秒）")
    ax.set_ylabel("通した回数（累計）")
    ax.set_title("1 分 100 回まで、のはずが：59〜61 秒に集中させたとき", loc="left", fontsize=11)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    mpl_save(fig, OUT / "limit-window.svg")

    # 2. 時間ごとの成功率
    names = {"unbounded": "全部ならべる", "bounded": "待ちの上限で断る", "per_client": "アプリごとの上限 ＋ 待ちの上限"}
    cols = {"unbounded": C.CORAL, "bounded": C.MUSTARD, "per_client": C.TEAL}
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.axvspan(10, 40, color=C.CORAL_L, alpha=0.6)
    ax.text(25, 50, "こわれたアプリが 1 秒 200 件", ha="center", color=C.CORAL, fontsize=10)
    for m, v in d["overload"].items():
        xs = [int(k) + 0.5 for k, y in v["timeline"].items() if y is not None]
        ys = [y for y in v["timeline"].values() if y is not None]
        ax.plot(xs, ys, color=cols[m], lw=2.4, label=names[m])
    ax.set_ylim(-3, 105)
    ax.set_xlabel("時刻（秒）")
    ax.set_ylabel("ふつうのアプリの成功（%）")
    ax.set_title("処理できるのは 1 秒 100 件。ふつうのアプリ 50 台の成功率", loc="left", fontsize=11)
    ax.legend(loc="center right", frameon=False, fontsize=9.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "limit-timeline.svg")

    # 3. 内訳
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ms = list(d["overload"])
    y = range(len(ms))
    left = [0] * len(ms)
    for key, lab, col in (("ok", "成功", C.TEAL), ("rejected", "すぐ断られた", C.MUSTARD), ("timeout", "待ちすぎてあきらめた", C.CORAL)):
        vals = [d["overload"][m]["normal"][key] for m in ms]
        ax.barh(y, vals, left=left, color=col, label=lab)
        left = [l + v for l, v in zip(left, vals)]
    for i, m in enumerate(ms):
        ax.text(left[i] + 40, i, f"無駄な処理 {d['overload'][m]['wasted']:,} 件", va="center", fontsize=10, color=C.GRAY_D)
    ax.set_yticks(list(y), [names[m] for m in ms])
    ax.invert_yaxis()
    ax.set_xlim(0, 5200)
    ax.set_xlabel("ふつうのアプリの頼み（件）")
    ax.legend(loc="lower right", frameon=False, fontsize=9.5, ncol=3, bbox_to_anchor=(1, 1.02))
    fig.tight_layout()
    mpl_save(fig, OUT / "limit-result.svg")


# ---------------------------------------------------------------- 008 シャーディング
def l008():
    import math
    d = json.loads((ANS / "A01-ARCH-008/experiment/shards.json").read_text(encoding="utf-8"))

    # 1. 輪
    f = Fig(1000, 420, "一貫性ハッシュ：キーは時計回りで最初に出会う点の台へ。台を足すと、そのすぐ手前のキーだけが動く")
    cols = {"db1": C.TEAL, "db2": C.MUSTARD, "db3": C.GRAY_D, "db4": C.CORAL, "db5": "#7a5ea8"}
    def ring(cx, cy, r, pts, keys, title, new=None):
        f.text(cx, cy - r - 30, title, size=13, weight="bold")
        f.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C.GRAY}" stroke-width="3"/>')
        for ang, n in pts:
            x, y = cx + r * math.sin(math.radians(ang)), cy - r * math.cos(math.radians(ang))
            f.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{cols[n]}" stroke="white" stroke-width="2"/>')
            f.text(x + 22 * math.sin(math.radians(ang)), y - 22 * math.cos(math.radians(ang)) + 4, n, size=10.5, weight="bold", color=cols[n])
        for ang, owner in keys:
            x, y = cx + (r - 24) * math.sin(math.radians(ang)), cy - (r - 24) * math.cos(math.radians(ang))
            c = cols[owner]
            f.parts.append(f'<rect x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" fill="{c}" opacity="0.75"/>')
    base = [(20, "db1"), (110, "db2"), (200, "db3"), (290, "db4")]
    ks = [5, 15, 40, 60, 80, 100, 130, 150, 170, 190, 215, 240, 260, 280, 305, 330, 350]
    def owner(a, pts):
        s = sorted(pts)
        return next((n for p, n in s if p >= a), s[0][1])
    ring(250, 230, 130, base, [(k, owner(k, base)) for k in ks], "4 台")
    p5 = base + [(160, "db5")]
    ring(720, 230, 130, p5, [(k, owner(k, p5)) for k in ks], "db5 を 160° に足す")
    f.arrow(420, 230, 550, 230, color=C.TEAL, label="動くのは 110°〜160° のキーだけ", label_size=11)
    f.note(40, 380, 920, 30, "■ はキー。点を台ごとに 100 個ずつ置く（仮想ノード）と、輪の上の受け持ちがそろう", size=11)
    f.save(OUT / "shard-ring.svg", "4台の輪にdb5の点を足すと、db5の点のすぐ手前にあったキーだけがdb5に移り、ほかのキーは動かない")

    # 2. 動く量と偏り
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    names = list(d["add"])
    short = ["余り", "一貫性 vnode 1", "一貫性 vnode 100"]
    ax.bar(short, [100 * d["add"][n]["moved"] for n in names], color=[C.CORAL, C.MUSTARD, C.TEAL])
    ax.axhline(20, color=C.GRAY_D, ls="--", lw=1)
    ax.text(-0.38, 22, "理想 20%", ha="left", color=C.GRAY_D, fontsize=10)
    for i, n in enumerate(names):
        ax.text(i, 100 * d["add"][n]["moved"] + 2, f"{100 * d['add'][n]['moved']:.1f}%", ha="center", fontsize=10.5)
    ax.set_ylim(0, 95)
    ax.set_title("4 台 → 5 台で動いた会員（10 万人）", loc="left", fontsize=10.5)
    vs = list(d["vnodes"])
    ax2.plot([int(v) for v in vs], [d["vnodes"][v]["imbalance"] for v in vs], marker="o", color=C.TEAL, lw=2.4)
    for v in vs:
        ax2.text(int(v), d["vnodes"][v]["imbalance"] + 0.05, f"{d['vnodes'][v]['imbalance']:.2f}", ha="center", fontsize=10)
    ax2.set_xscale("log")
    ax2.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    ax2.set_xlabel("台ごとの仮想ノードの数")
    ax2.set_ylim(0.9, 2.1)
    ax2.set_title("5 台の偏り（いちばん多い台 ÷ 平均）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "shard-move.svg")

    # 3. 書きこみの集中
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    o = d["orders"]
    nodes = list(o["range"])
    x = range(len(nodes))
    ax.bar([i - 0.2 for i in x], [o["range"][n] for n in nodes], 0.4, color=C.CORAL, label="番号の範囲で分ける")
    ax.bar([i + 0.2 for i in x], [o["hash"][n] for n in nodes], 0.4, color=C.TEAL, label="ハッシュで分ける")
    ax.set_xticks(list(x), nodes)
    ax.set_title("新しい注文 1 万件の行き先", loc="left", fontsize=10.5)
    ax.legend(frameon=False, fontsize=9.5)
    hot = d["hot"]
    ns = list(hot)
    ax2.bar([f"{n} 個" for n in ns], [hot[n]["imbalance"] for n in ns], color=[C.CORAL, C.MUSTARD, C.TEAL])
    for i, n in enumerate(ns):
        ax2.text(i, hot[n]["imbalance"] + 0.03, f"{hot[n]['imbalance']:.2f}\n読むのに {hot[n]['reads']} 回", ha="center", fontsize=10)
    ax2.set_ylim(0, 2.7)
    ax2.set_title("在庫のキーに書きこみの 30%：散らす数と偏り", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "shard-hot.svg")


# ---------------------------------------------------------------- 009 設計を比べる
def l009():
    W = ROOT / "1-workspace/16-arch/09-design/fixtures"
    nfr = json.loads((W / "nfr.json").read_text(encoding="utf-8"))
    data = json.loads((W / "options.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(ANS / "A01-ARCH-009"))
    import compare
    opts, weights = data["options"], data["weights"]

    # 1. 要件で絞る
    reqs = ["可用性", "処理できる数", "p99", "売りすぎ", "費用"]
    sc = dict(compare.score(opts, weights))
    f = Fig(1000, 400, "要件で絞ってから、重みで比べる（重みの点だけなら A が 1 位）")
    x0, y0, cw, rh = 300, 80, 100, 50
    for j, r in enumerate(reqs + ["重みの点"]):
        f.text(x0 + j * cw + cw / 2, y0 - 12, r, size=11.5, weight="bold")
    for i, (name, o) in enumerate(opts.items()):
        y = y0 + i * rh
        bad = compare.check(o, nfr)
        f.text(30, y + 30, name, size=12, anchor="start", weight="bold" if not bad else "normal",
               color=C.INK if not bad else C.GRAY_D)
        for j, r in enumerate(reqs):
            ok = r not in bad
            f.box(x0 + j * cw + 6, y + 6, cw - 12, rh - 12, "○" if ok else "×",
                  fill=C.TEAL_L if ok else C.CORAL_L, stroke=C.TEAL if ok else C.CORAL, size=14)
        f.box(x0 + len(reqs) * cw + 6, y + 6, cw - 12, rh - 12, f"{sc[name]:.2f}",
              fill=C.MUSTARD_L if not bad else C.WHITE, stroke=C.MUSTARD if not bad else C.GRAY, size=13)
    f.note(30, y0 + 5 * rh + 14, 940, 40, "要件を満たすのは B と C だけ。その中で点の高い B（3.30）を選ぶ。点の高い A（3.80）と E（3.70）は、要件を満たさない", size=11.5)
    f.save(OUT / "design-filter.svg", "5つの案のうち、要件を全部満たすのはBとCだけ。重みの点だけならAが3.80で1位だが、Aは処理できる数が足りない。残った中でBの3.30を選ぶ")

    # 2. 重みの変化
    plt = mpl_setup()
    b, c = opts["B キュー＋Saga＋キャッシュ"], opts["C 大きいDB＋読み取りの複製"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, crit in zip(axes, ["運用の楽さ", "伸びしろ"]):
        ws = [i / 100 for i in range(0, 101)]
        def total(o, w):
            rest = {k: v for k, v in weights.items() if k != crit}
            rs = sum(rest.values())
            return w * o["scores"][crit] + (1 - w) * sum(o["scores"][k] * v for k, v in rest.items()) / rs
        ax.plot(ws, [total(b, w) for w in ws], color=C.TEAL, lw=2.4, label="B キュー＋Saga＋キャッシュ")
        ax.plot(ws, [total(c, w) for w in ws], color=C.MUSTARD, lw=2.4, label="C 大きいDB＋読み取りの複製")
        ax.axvline(weights[crit], color=C.GRAY_D, ls="--", lw=1)
        ax.text(weights[crit] + 0.01, 1.3, f"いま {weights[crit]}", color=C.GRAY_D, fontsize=10)
        fw = compare.flip_weight(b, c, weights, crit)
        ax.plot([fw], [total(b, fw)], "o", color=C.CORAL)
        ax.text(fw + 0.02, total(b, fw) + 0.15, f"{fw:.2f} で同点", color=C.CORAL, fontsize=10.5)
        ax.set_ylim(1, 5)
        ax.set_xlabel(f"「{crit}」の重み（ほかは比を保つ）")
        ax.set_title(f"「{crit}」の重みを変えると", loc="left", fontsize=10.5)
    axes[0].set_ylabel("重みの点")
    axes[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "design-weight.svg")

    # 3. ADR
    f = Fig(1000, 410, "ADR：1 つの判断と、その理由を残す。決めたあとは書きかえず、新しい ADR で置きかえる")
    secs = [("状態・日付", "提案 → 承認・却下 → 置きかえ済み"), ("背景", "なぜ決める必要があるのか"),
            ("検討した案", "選ばなかった案も 2 つ以上"), ("決定", "何を選んだか"), ("結果", "良いことと、悪いことの両方")]
    for i, (h, d) in enumerate(secs):
        y = 60 + i * 56
        f.box(40, y, 170, 44, h, fill=C.TEAL_L, stroke=C.TEAL, size=13)
        f.text(225, y + 27, d, size=12, anchor="start")
    f.box(560, 60, 400, 100, "ADR-0001 1 台の DB（置きかえ済み）", fill=C.GRAY, stroke=C.GRAY_D, size=12.5,
          sub="消さずに残す。なぜそうしたかが分かる")
    f.box(560, 200, 400, 100, "ADR-0004 キューと Saga（承認）", fill=C.TEAL_L, stroke=C.TEAL, size=12.5,
          sub="置きかえ：ADR-0001")
    f.arrow(760, 198, 760, 162, color=C.TEAL)
    f.text(772, 184, "置きかえる", size=10.5, anchor="start", color=C.TEAL)
    f.note(40, 350, 920, 34, "見本の 5 つのうち 3 つに問題：案が 1 つだけ・悪い結果がない（AI が書いた 0002）、背景がない、状態「決定」", size=11)
    f.save(OUT / "design-adr.svg", "ADRは状態、背景、検討した案、決定、結果の5つでできている。古いADR-0001は消さずに置きかえ済みとして残し、新しいADR-0004から置きかえを示す")


if __name__ == "__main__":
    names = sys.argv[1:] or [k[1:] for k in dir() if k.startswith("l0")]
    for n in names:
        globals()[f"l{n}"]()
        print(f"l{n} を作りました")
