"""13章の図を作る。 python 2-materials/tools/figs/ch13.py [レッスン番号...]"""

import importlib.util
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/13-data/img"
ANS = ROOT / "2-materials/answers/advanced/data"
WS = ROOT / "1-workspace/13-data"


def _mod(path, name):
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 大きなデータを速く
def l001():
    b = json.loads((ANS / "A01-DATA-001/experiment/bench.json").read_text(encoding="utf-8"))
    cols = ["date", "store_id", "store_name", "category", "item_id", "qty", "price", "member_id"]
    need = {"date", "store_id", "qty", "price"}

    # 1. 行の形と列の形
    f = Fig(1000, 420, "CSV は行ごと、Parquet は列ごとに並ぶ。問いに要る列と行グループだけを読む")
    f.text(40, 70, "CSV：1 行に全部の列。8 月の 4 列だけほしくても、全部の行を読む", size=12, anchor="start", weight="bold")
    for i in range(6):
        y = 84 + i * 26
        f.rect(40, y, 400, 20, fill=C.CORAL_L, stroke=C.CORAL, rx=2)
        f.text(48, y + 15, "2026-08-…, 54, 店舗054, コーヒー, 32, 1, 460, …", size=9.5, anchor="start", color=C.GRAY_D)
    f.text(40, 262, "500 万行 → 243 MB を、頭から全部読んで解く", size=11, anchor="start", color=C.CORAL)
    f.text(500, 70, "Parquet：行グループ（10 万行）ごとに、列をまとめて置く", size=12, anchor="start", weight="bold")
    for g in range(6):
        y = 84 + g * 26
        f.text(560, y + 15, f"組 {g + 1}" if g < 5 else "…", size=9.5, anchor="end", color=C.GRAY_D)
        aug = g in (2, 3)
        for j, c in enumerate(cols):
            x = 568 + j * 50
            on = aug and c in need
            f.rect(x, y, 44, 20, fill=C.TEAL if on else (C.TEAL_L if c in need else C.WHITE), stroke=C.TEAL if c in need else C.GRAY, rx=2)
    for j, c in enumerate(cols):
        f.text(590 + j * 50, 252, c, size=8.5, color=C.TEAL if c in need else C.GRAY_D)
    f.note(500, 280, 460, 60, "各組の各列に、最小と最大が書いてある。8 月を含まない組は読まずに飛ばし、\n要らない列（白）も読まない。読む量は、列で 28%、組で 14%（50 組のうち 7 組）", size=10.5)
    f.note(40, 300, 420, 40, "読む量：243 MB の全部", size=10.5)
    f.text(500, 380, "500 万行 → 30.8 MB（zstd で圧縮）。読むのは、その一部だけ", size=11, anchor="start", color=C.TEAL)
    f.save(OUT / "fast-layout.svg", "CSVは行ごとに全部の列が並び、全部読む。Parquetは行グループごとに列がまとまり、要る4列と8月を含む組だけを読む")

    # 2. 速さとメモリ
    ways = b["ways"]
    f = Fig(1000, 470, "同じ問い（8 月の店舗の売上の上位 5 店）を 8 つのやり方で。時間は対数の目盛り")
    X = lambda ms: 300 + (math.log10(ms) - 0) / (math.log10(5000) - 0) * 420
    for t in (1, 10, 100, 1000):
        f.line(X(t), 60, X(t), 410, color=C.GRAY)
        f.text(X(t), 428, f"{t:,} ms", size=9.5, color=C.GRAY_D)
    f.text(870, 60, "増えたメモリ", size=11, weight="bold")
    for i, (name, ms, mem) in enumerate(ways):
        y = 72 + i * 42
        col = C.CORAL if "CSV" in name or "csv" in name else C.TEAL
        f.text(290, y + 19, name, size=11, anchor="end")
        f.rect(300, y + 4, max(3, X(ms) - 300), 24, fill=col, stroke=col, rx=3)
        f.text(X(ms) + 8, y + 21, f"{ms:,} ms", size=10.5, anchor="start")
        f.rect(820, y + 4, max(2, mem / 820 * 120), 24, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=3)
        f.text(830 + mem / 820 * 120, y + 21, f"{mem} MB", size=10.5, anchor="start")
    f.text(500, 458, "500 万行。速いものは 5 回測った最小。メモリはライブラリを読み込んだあとから増えた分。答えは 8 つとも同じ", size=10, color=C.GRAY_D)
    f.save(OUT / "fast-bench.svg", "Pythonのcsvは3.7秒でメモリはほぼ増えない。PolarsでCSVを全部読むと82msで802MB。Parquetにすると2〜10msで36〜77MB")

    # 3. 列ごとの大きさ
    f = Fig(1000, 360, "500 万行の Parquet の中身：列ごとの、圧縮後の大きさ")
    tot = sum(b["columns"].values())
    for i, (c, v) in enumerate(b["columns"].items()):
        y = 66 + i * 30
        col = C.TEAL if c in need else C.GRAY
        f.text(170, y + 17, c, size=11.5, anchor="end", color=C.TEAL if c in need else C.INK)
        w = max(2, v / tot * 900)
        f.rect(180, y + 3, w, 20, fill=col, stroke=col, rx=3)
        f.text(188 + w, y + 18, f"{v / 1e6:.2f} MB（{v / tot:.1%}）" if v > 1e5 else f"{v / 1e3:.1f} KB", size=10.5, anchor="start")
    f.note(560, 200, 400, 100, "date は日付の順に並んでいるので、同じ値が続き 7 KB に縮む。\nstore_name は文字でも、店舗の数（120）だけの辞書に\n置きかわるので、数の store_id とほぼ同じ大きさ。\n会員番号は、ばらばらの値なので縮みにくい", size=10.5)
    f.save(OUT / "fast-columns.svg", "列ごとの大きさは会員番号が34%で最大。日付は並んでいるので7KB。店舗名は文字でも店舗IDとほぼ同じ")


# ---------------------------------------------------------------- 002 データの品質を守る
def l002():
    exp = ANS / "A01-DATA-002/experiment"
    S = _mod(ANS / "A01-DATA-002/schema.py", "schema_sol")
    Q = _mod(ANS / "A01-DATA-002/quality.py", "quality_sol")
    stores = {int(r["store_id"]) for r in S.read(exp / "stores.csv")[1]}
    hist = Q.to_num(S.read(exp / "history.csv")[1])

    # 1. 2 段の関所
    f = Fig(1000, 330, "関所は 2 段：1 行ずつの検査（スキーマ）と、1 日分の全体の検査")
    boxes = [(30, "届いたファイル", ["見出し（列の名前）"], C.WHITE, C.GRAY_D),
             (250, "1 行ずつ", ["型・空・最小・許す値", "重複・ない店舗"], C.TEAL_L, C.TEAL),
             (500, "1 日分の全体", ["日付・届いた店舗・欠けた品目", "1 個の値段・量（これまでと比べる）"], C.MUSTARD_L, C.MUSTARD),
             (790, "判定", ["pass：取りこむ", "warn：取りこんで知らせる", "stop：取りこまない"], C.WHITE, C.INK)]
    for x, t, lines, fill, st in boxes:
        w = 200 if x != 500 else 250
        f.rect(x, 70, w, 130, fill=fill, stroke=st)
        f.text(x + w / 2, 98, t, size=13, weight="bold")
        for j, line in enumerate(lines):
            f.text(x + w / 2, 128 + j * 22, line, size=10.5)
    for a, b in ((230, 250), (450, 500), (750, 790)):
        f.arrow(a, 135, b, 135)
    f.rect(250, 240, 200, 50, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(350, 270, "外した行は、別の場所へ（隔離）", size=10.5)
    f.arrow(350, 200, 350, 240)
    f.text(625, 270, "1 行ずつは正しくても、ここで見つかることがある", size=10.5, color=C.MUSTARD)
    f.save(OUT / "quality-gate.svg", "届いたファイルの見出しを見て、1行ずつ型や重複を確かめ、外した行は隔離する。次に1日分の全体をこれまでと比べ、pass・warn・stopを決める")

    # 2. 4 日分
    rows_out = []
    for d in ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]:
        header, rows = S.read(exp / "incoming" / f"{d}.csv")
        h = S.check_header(header)
        if h["missing"]:
            rows_out.append((d, f"列が違う（{h['missing'][0]} → {h['extra'][0]}）", "―", "stop"))
            continue
        p = S.validate(rows, stores)
        good, bad = S.split(rows, p)
        res = Q.run_checks(Q.to_num(good), hist, stores, d)
        rows_out.append((d, f"{len(p)} 件（{len(bad)} 行を隔離）" if p else "なし",
                         "、".join(f"{n}" for n, _, _ in res) or "なし", Q.gate(res)))
    f = Fig(1000, 300, "届いた 4 日分の判定")
    xs, heads = [110, 380, 650, 880], ["日付", "1 行ずつの問題", "全体の検査で見つかったもの", "判定"]
    for x, h in zip(xs, heads):
        f.text(x, 72, h, size=11.5, weight="bold")
    notes = {"2026-12-01": "ふつうの日", "2026-12-02": "壊れ方が 6 種類",
             "2026-12-03": "店舗 77 が銭の単位、7 店が届かない", "2026-12-04": "qty が quantity に"}
    for i, (d, a, b, g) in enumerate(rows_out):
        y = 88 + i * 48
        col = {"pass": C.TEAL_L, "warn": C.MUSTARD_L, "stop": C.CORAL_L}[g]
        f.rect(30, y, 940, 40, fill=col, stroke=C.GRAY, rx=4)
        f.text(xs[0], y + 18, d, size=11.5, weight="bold")
        f.text(xs[0], y + 33, notes[d], size=8.5, color=C.GRAY_D)
        f.text(xs[1], y + 25, a, size=11)
        f.text(xs[2], y + 25, b, size=11)
        f.text(xs[3], y + 25, g, size=12, weight="bold")
    f.text(500, 290, "12/3 は、1 行ずつの検査をすべて通った。全体の検査（届いた店舗・1 個の値段）だけが見つけた", size=10.5, color=C.CORAL)
    f.save(OUT / "quality-days.svg", "12/1はpass。12/2は行の問題23件でwarn。12/3は行の問題0件なのに、届かない店と値段でstop。12/4は列が違いstop")

    # 3. 予測への影響
    _, r3 = S.read(exp / "incoming" / "2026-12-03.csv")
    b3 = Q.to_num(r3)
    f0, f1 = Q.forecast(hist), Q.forecast(hist + b3)
    f = Fig(1000, 300, "12/3 を確かめずに取りこむと、次の日の予測が狂う（直近 7 日の平均）")
    items = [("会社全体", sum(f0.values()), sum(f1.values())), ("店舗 77", f0[77], f1[77])]
    for i, (name, a, b) in enumerate(items):
        y = 80 + i * 100
        mx = max(a, b)
        f.text(150, y + 28, name, size=13, anchor="end", weight="bold")
        for j, (lab, v, col) in enumerate((("11 月まで", a, C.TEAL), ("12/3 も入れる", b, C.CORAL))):
            w = v / mx * 470
            f.rect(170, y + j * 34, w, 26, fill=col, stroke=col, rx=3)
            f.text(178 + w, y + j * 34 + 18, f"{lab}：{v:,} 円", size=11, anchor="start")
        f.text(950, y + 40, f"{b / a:.2f} 倍", size=14, anchor="end", weight="bold", color=C.CORAL)
    f.text(500, 285, "店舗 77 の 1 日分の単位の間違いだけで、会社全体の予測が 1.17 倍になった", size=10.5, color=C.GRAY_D)
    f.save(OUT / "quality-forecast.svg", "確かめずに取りこむと、会社全体の予測が1.17倍、店舗77は16.7倍になった")


# ---------------------------------------------------------------- 003 ワークフローの道具
def l003():
    D = _mod(ANS / "A01-DATA-003/dag.py", "dag")
    R = _mod(ANS / "A01-DATA-003/runner.py", "runner_sol")
    P = _mod(WS / "03-workflow/pipeline.py", "pipeline_wf")
    wall, path = D.critical_path(P.DEPS, P.DURATION)
    pos = {"extract_sales": (90, 90), "extract_stores": (90, 170), "extract_weather": (90, 300), "validate": (290, 130),
           "load": (450, 130), "aggregate": (590, 210), "forecast": (740, 210), "report": (890, 210), "notify": (890, 310)}

    def draw_graph(f, color_of, label_of):
        for t, ps in P.DEPS.items():
            for q in ps:
                (x1, y1), (x2, y2) = pos[q], pos[t]
                on = q in path and t in path
                c = C.CORAL if on else C.GRAY_D
                if x1 == x2:
                    f.arrow(x1, y1 + 22, x2, y2 - 22, color=c)
                else:
                    f.arrow(x1 + 62, y1, x2 - 62, y2, color=c)
        for t, (x, y) in pos.items():
            fill, st = color_of(t)
            f.rect(x - 62, y - 22, 124, 44, fill=fill, stroke=st, rx=6)
            f.text(x, y - 3, t, size=10.5, weight="bold")
            f.text(x, y + 13, label_of(t), size=9.5, color=C.GRAY_D)

    # 1. つながり
    f = Fig(1000, 380, f"夜の処理の DAG：同時に動かせば最短 {wall} 分（順に全部なら {sum(P.DURATION.values())} 分）")
    draw_graph(f, lambda t: (C.CORAL_L, C.CORAL) if t in path else (C.TEAL_L, C.TEAL), lambda t: f"{P.DURATION[t]} 分")
    f.note(250, 290, 480, 56, "赤い道すじ（いちばん長い道）が、全体の時間を決める。\n左の 3 つの取りこみは、同時に動かせる。notify は前が失敗しても動く（all_done）", size=10.5)
    f.save(OUT / "workflow-dag.svg", "取りこみ3つは同時に動かせ、天気→集計→予測→報告→知らせの道が最も長く69分。順に全部なら96分")

    # 2. 12/3 の状態
    P.reset_flaky()
    st = R.run_day("2026-12-03", P.DEPS, P.run_task, P.TRIGGER, retry_on=(P.TransientError,), no_retry=(P.DataError,))
    col = {"success": (C.TEAL_L, C.TEAL), "failed": (C.CORAL_L, C.CORAL), "upstream_failed": (C.GRAY, C.GRAY_D)}
    f = Fig(1000, 380, "12/3：検品（validate）で止まり、後ろの 4 つは upstream_failed。notify だけは動いて知らせた")
    draw_graph(f, lambda t: col[st[t]["status"]], lambda t: f"{st[t]['status']}（{st[t]['attempts']} 回）")
    f.note(250, 290, 480, 56, "天気は回線の失敗で 3 回目に成功（やり直す）。検品の stop はデータの誤りなので、\nやり直さない。送り直されたら、取りこみと、その後ろだけを動かす（64 分）", size=10.5)
    f.save(OUT / "workflow-states.svg", "12/3は天気が3回目で成功、検品がfailed、後ろの4つがupstream_failed、知らせはsuccess")

    # 3. 比べ
    f = Fig(1000, 300, "同じ 4 日分を、cron の 1 本のスクリプトと、ワークフローで")
    heads = ["", "終わった日", "12/4（回線が 3 回切れた）", "動いた分", "同じ日の重複", "送り直しの日"]
    xs = [100, 240, 420, 600, 740, 880]
    for x, h in zip(xs, heads):
        f.text(x, 72, h, size=11, weight="bold")
    rows = [("cron の 1 本", "2 日", "失敗（全体を 3 回やり直し）", "535 分", "12/2 が 2 回", "全部やり直し 96 分"),
            ("ワークフロー", "3 日 ＋ 12/3 は止めて知らせた", "成功（仕事ごとにやり直し）", "484 分", "なし（上書き）", "続きから 64 分")]
    for i, r in enumerate(rows):
        y = 90 + i * 70
        f.rect(30, y, 940, 58, fill=C.CORAL_L if i == 0 else C.TEAL_L, stroke=C.GRAY, rx=4)
        for x, v in zip(xs, r):
            if "＋" in v:
                a, b = v.split(" ＋ ")
                f.text(x, y + 24, a, size=11.5)
                f.text(x, y + 42, "＋" + b, size=9.5, color=C.GRAY_D)
            else:
                f.text(x, y + 34, v, size=11.5, weight="bold" if x == 100 else "normal")
    f.text(500, 270, "動いた分は、仕事の分 × 動かした回数の合計（作り物の時間）。重複は、売上を INSERT で足したために起きた", size=10, color=C.GRAY_D)
    f.save(OUT / "workflow-compare.svg", "cronの1本で終わったのは2日だけで、12/2が重複し535分。ワークフローは3日終わり、12/3を止めて知らせ、重複なしで484分")


# ---------------------------------------------------------------- 004 A/Bテストと統計
def l004():
    T = _mod(ANS / "A01-DATA-004/abtest.py", "abtest")
    Pf = _mod(ANS / "A01-DATA-004/pitfalls.py", "pitfalls")
    rows = T.load(ANS / "A01-DATA-004/experiment/ab_sessions.csv")

    # 1. 日ごとの合計で
    f = Fig(1000, 500, "その日までの合計で見た差（帯は 95% 信頼区間）と、その日だけの差（点）")
    X = lambda d: 100 + (d - 1) / 13 * 820
    Y = lambda v: 370 - v * 100 * 40
    for v in (-2, 0, 2, 4, 6):
        f.line(100, Y(v / 100), 920, Y(v / 100), color=C.GRAY if v else C.INK)
        f.text(90, Y(v / 100) + 4, f"{v:+d} pt" if v else "0", size=10, anchor="end", color=C.GRAY_D)
    cum = []
    for d in range(1, 15):
        c = T.counts(rows, lambda r, d=d: r["day"] <= d)
        cum.append((d, T.two_prop_test(*c["A"], *c["B"])))
    band = " L".join(f"{X(d):.1f},{Y(t['ci'][1]):.1f}" for d, t in cum) + " L" + " L".join(f"{X(d):.1f},{Y(t['ci'][0]):.1f}" for d, t in reversed(cum))
    f.path("M" + band + " Z", fill=C.TEAL_L, stroke=C.TEAL_L)
    f.path("M" + " L".join(f"{X(d):.1f},{Y(t['diff']):.1f}" for d, t in cum), stroke=C.TEAL, sw=2.5)
    for d, v in Pf.daily_lift(rows):
        f.circle(X(d), Y(v), 4.5, fill=C.MUSTARD, stroke=C.MUSTARD)
    f.line(X(1), Y(0.008), X(14), Y(0.008), color=C.CORAL, dash="5,4")
    f.text(X(14), Y(0.008) + 16, "本当の効果 +0.8 pt（4 日目から）", size=10, anchor="end", color=C.CORAL)
    for d in (1, 7, 14):
        f.text(X(d), 476, f"{d} 日目", size=10, color=C.GRAY_D)
    f.note(560, 56, 360, 58, "1 日目で止めると「+3.3 pt」と報告していた。\n最初の 3 日は目新しさで大きく、合計の差は日ごとに縮んだ", size=10.5)
    f.save(OUT / "ab-cumulative.svg", "合計の差は1日目の3.3ポイントから14日目の1.25ポイントへ縮んだ。本当の効果は4日目からの0.8ポイント")

    # 2. のぞき見と、たくさんの組
    fp = Pf.peeking_false_positive(n_sims=2000)
    seg = Pf.segment_tests(rows)
    f = Fig(1000, 380, "差がないのに「差がある」と言ってしまう 2 つの誤り")
    f.text(220, 70, "差がない実験を 2,000 回", size=12, weight="bold")
    for i, (lab, v, col) in enumerate((("最後にだけ検定", fp["end"], C.TEAL), ("毎日のぞいて止める", fp["peek"], C.CORAL))):
        x = 120 + i * 200
        h = v * 1000
        f.rect(x, 320 - h, 90, h, fill=col, stroke=col, rx=3)
        f.text(x + 45, 312 - h, f"{v:.1%}", size=13, weight="bold")
        f.text(x + 45, 345, lab, size=11)
    f.line(100, 320 - 50, 420, 320 - 50, color=C.INK, dash="4,4")
    f.text(425, 274, "5%", size=10, anchor="start")
    f.text(720, 70, f"{len(seg)} の組で検定した p 値", size=12, weight="bold")
    import math as _m
    YP = lambda p: 90 + (-_m.log10(max(p, 1e-4))) / 4 * 230
    for i, (g, d, p) in enumerate(sorted(seg, key=lambda x: x[2])):
        x = 500 + i * 11
        f.circle(x, 320 - (YP(p) - 90), 4, fill=C.CORAL if p < 0.05 else C.GRAY_D, stroke=C.WHITE)
    for p, lab in ((0.05, "p = 0.05"), (0.05 / 42, "Holm の最初の線（0.05 ÷ 42）")):
        y = 320 - (YP(p) - 90)
        f.line(495, y, 965, y, color=C.CORAL if p == 0.05 else C.TEAL, dash="4,4")
        f.text(965, y - 5, lab, size=9.5, anchor="end", color=C.CORAL if p == 0.05 else C.TEAL)
    f.text(730, 345, "赤の 2 組は偶然でも出る数（42 × 5% ≒ 2）。Holm で直すと 0 組", size=10, color=C.GRAY_D)
    f.save(OUT / "ab-pitfalls.svg", "差がない実験で、最後にだけ検定すると5.5%、毎日のぞくと22.7%が差ありになる。42組の検定では2組がp<0.05だが、Holmで直すと0組")

    # 3. 人数
    f = Fig(1000, 330, "見つけたい差が小さいほど、たくさんの人数が要る（今の割合 10%、有意水準 5%、検出力 80%）")
    mdes = [0.004, 0.006, 0.008, 0.012, 0.02]
    for i, m in enumerate(mdes):
        n = T.sample_size(0.10, m)
        y = 70 + i * 44
        f.text(170, y + 20, f"+{m * 100:.1f} pt", size=12, anchor="end")
        w = n / 90000 * 620
        f.rect(180, y + 4, w, 26, fill=C.TEAL if m == 0.008 else C.TEAL_L, stroke=C.TEAL, rx=3)
        f.text(188 + w, y + 22, f"{n:,} 人（1 組）", size=11, anchor="start")
    c4 = T.counts(rows, lambda r: r["day"] >= 4)["A"][1]
    for n, lab, col in ((20937, "14 日間の A：20,937", C.INK), (c4, f"4 日目以降の A：{c4:,}", C.CORAL)):
        x = 180 + n / 90000 * 620
        f.line(x, 62, x, 290, color=col, dash="4,4")
        f.text(x + 4, 305 if col == C.CORAL else 318, lab, size=10, anchor="start", color=col)
    f.save(OUT / "ab-power.svg", "0.8ポイントを見つけるには1組22855人が要る。4日目以降の人数では足りない")


# ---------------------------------------------------------------- 005 時系列の分析
def l005():
    from datetime import date as _d
    D = _mod(ANS / "A01-DATA-005/decompose.py", "decompose")
    F = _mod(ANS / "A01-DATA-005/forecast.py", "forecast_ts")
    ds, xs = D.load(ANS / "A01-DATA-005/experiment/daily_orders.csv")
    r = D.decompose(xs, 7, "multiplicative")
    a, b = ds.index(_d(2026, 2, 1)), ds.index(_d(2026, 4, 15))

    # 1. 分解
    f = Fig(1000, 610, "注文数を 3 つに分ける（2026 年 2〜4 月、かけ算の分解、周期 7 日）")
    panels = [("注文数", xs, C.INK), ("伸び（7 日の移動平均）", r["trend"], C.TEAL),
              ("曜日の波", r["seasonal"], C.MUSTARD), ("残り", r["remainder"], C.CORAL)]
    X = lambda i: 200 + (i - a) / (b - a) * 760
    for k, (lab, ys, col) in enumerate(panels):
        top = 60 + k * 122
        vs = [ys[i] for i in range(a, b + 1) if ys[i] is not None]
        lo, hi = min(vs), max(vs)
        if k == 1:
            lo, hi = min(x for x in xs[a:b + 1] if x > 8000), max(xs[a:b + 1])
        Y = lambda v: top + 96 - (v - lo) / (hi - lo) * 90
        f.rect(190, top, 780, 104, fill=C.WHITE, stroke=C.GRAY, rx=3)
        f.text(180, top + 56, lab, size=11, anchor="end", weight="bold")
        pts = [f"{X(i):.1f},{Y(ys[i]):.1f}" for i in range(a, b + 1) if ys[i] is not None]
        f.path("M" + " L".join(pts), stroke=col, sw=1.8)
    o = ds.index(_d(2026, 3, 14))
    f.line(X(o), 56, X(o), 545, color=C.CORAL, dash="4,4")
    f.text(X(o) + 6, 74, "3/14 障害", size=10, anchor="start", color=C.CORAL)
    f.note(260, 556, 640, 34, "障害の 1 日が、前後 7 日の移動平均を下げる。そのせいで、まわりの日の「残り」が高く見える", size=10)
    f.save(OUT / "ts-decompose.svg", "注文数を伸び・曜日の波・残りに分けた。3月14日の障害で移動平均が下がり、前後の日の残りが高く見える")

    # 2. キャンペーンの効果
    dec, nov = (_d(2026, 12, 1), _d(2026, 12, 25)), (_d(2026, 11, 1), _d(2026, 11, 25))
    adj = D.seasonally_adjust(xs, r["seasonal"], "multiplicative")
    ratio = lambda y, s: D.window_sum(ds, s, _d(y, 12, 1), _d(y, 12, 25)) / D.window_sum(ds, s, _d(y, 11, 1), _d(y, 11, 25)) - 1
    prev = (ratio(2024, adj) + ratio(2025, adj)) / 2
    items = [("12 月 ÷ 11 月（そのまま）", ratio(2026, xs), C.CORAL),
             ("曜日を外し、前の 2 年の比で割る", (1 + ratio(2026, adj)) / (1 + prev) - 1, C.MUSTARD),
             ("前の年（365 日前）と比べた伸びの差", F.campaign_effect(ds, xs, dec, nov, lag=365), C.MUSTARD),
             ("前の年（364 日前）と比べた伸びの差", F.campaign_effect(ds, xs, dec, nov), C.TEAL),
             ("同じ計算を、キャンペーンのない 2025 年で", F.campaign_effect(ds, xs, (_d(2025, 12, 1), _d(2025, 12, 25)), (_d(2025, 11, 1), _d(2025, 11, 25))), C.GRAY_D)]
    f = Fig(1000, 340, "12 月のキャンペーンの効果を、どう見積もるか（作ったときの本当の効果は +4%）")
    for i, (lab, v, col) in enumerate(items):
        y = 66 + i * 46
        f.text(400, y + 20, lab, size=11.5, anchor="end")
        w = max(v, 0.002) * 3500
        f.rect(410, y + 4, w, 26, fill=col, stroke=col, rx=3)
        f.text(418 + w, y + 22, f"{v:+.1%}", size=12, anchor="start", weight="bold")
    xt = 410 + 0.04 * 3500
    f.line(xt, 56, xt, 300, color=C.INK, dash="4,4")
    f.text(xt + 4, 318, "本当の効果 +4%", size=10, anchor="start")
    f.save(OUT / "ts-campaign.svg", "12月と11月をそのまま比べると14.1%、曜日と季節を外すと4%台、365日前と比べると5.9%、364日前なら4.8%、キャンペーンのない年は0.2%")

    # 3. 予測を確かめる
    n = ds.index(_d(2026, 11, 30)) + 1
    origins = list(range(n - 7 * 20, n - 13, 7))
    f = Fig(1000, 330, f"予測の確かめ方：起点をずらしながら、その日より前だけで 14 日先を予測する（{len(origins)} 回）")
    for k in range(5):
        y = 64 + k * 22
        x0 = 80 + k * 36
        f.rect(60, y, x0 - 60, 14, fill=C.TEAL_L, stroke=C.TEAL, rx=2)
        f.rect(x0, y, 60, 14, fill=C.CORAL_L, stroke=C.CORAL, rx=2)
    f.text(60, 190, "青：予測に使う過去　赤：確かめる 14 日", size=10, anchor="start", color=C.GRAY_D)
    meths = [("最後の値のまま", F.naive), ("364 日前の同じ曜日", lambda x, h: F.seasonal_naive(x, 364, h)),
             ("1 週前の同じ曜日", lambda x, h: F.seasonal_naive(x, 7, h)), ("曜日の波 ＋ 直線", F.weekday_trend)]
    for i, (lab, fn) in enumerate(meths):
        mae, mape = F.backtest(xs, fn, 14, origins)
        y = 62 + i * 58
        f.text(560, y + 20, lab, size=11.5, anchor="end")
        w = mape * 2800
        col = C.TEAL if i == 3 else (C.MUSTARD if i == 2 else C.GRAY_D)
        f.rect(570, y + 4, w, 26, fill=col, stroke=col, rx=3)
        f.text(578 + w, y + 22, f"{mape:.1%}（{mae:,.0f} 件）", size=11, anchor="start")
    f.text(760, 300, "平均の誤差（14 日先まで）", size=10, color=C.GRAY_D)
    f.save(OUT / "ts-backtest.svg", "起点をずらして19回確かめると、誤差は最後の値のまま9.7%、364日前8.2%、1週前2.8%、曜日の波と直線2.4%")


# ---------------------------------------------------------------- 006 ストリーム処理
def l006():
    Wn = _mod(ANS / "A01-DATA-006/windows.py", "windows")
    S = _mod(ANS / "A01-DATA-006/stream.py", "stream")
    ev = Wn.load(ANS / "A01-DATA-006/experiment/orders_stream.jsonl")
    u = Wn.dedup(ev)

    # 1. 注文した時刻と届いた時刻
    f = Fig(1000, 460, "注文した時刻（横）と、届いた時刻（縦）。12:15〜12:40")
    t0, t1 = 900, 2400
    X = lambda t: 90 + (t - t0) / (t1 - t0) * 860
    Y = lambda t: 400 - (t - t0) / (t1 - t0) * 340
    f.rect(90, 60, 860, 340, fill=C.WHITE, stroke=C.GRAY)
    for m in range(15, 41, 5):
        t = m * 60
        f.text(X(t), 420, f"12:{m:02d}", size=10, color=C.GRAY_D)
        f.text(80, Y(t) + 4, f"12:{m:02d}", size=10, anchor="end", color=C.GRAY_D)
    f.line(X(t0), Y(t0), X(t1), Y(t1), color=C.GRAY_D, dash="4,4")
    for e in u:
        if t0 <= e["event_time"] < t1 and e["arrival_time"] < t1:
            late = e["arrival_time"] - e["event_time"] > 20
            col = C.CORAL if e["store"] == 17 and late else (C.MUSTARD if late else C.TEAL)
            f.circle(X(e["event_time"]), Y(e["arrival_time"]), 2.4 if not late else 3.2, fill=col, stroke=col)
    f.note(560, 256, 370, 58, "点線の上のすぐ近く：ふつうは数秒で届く。\n黄色：たまに 30〜120 秒遅れる", size=10.5)
    f.note(560, 326, 370, 58, "赤：店 17 は回線が切れ、12:20〜12:35 の注文を\n12:35:30 ごろにまとめて送った（横に並ぶ）", size=10.5)
    f.save(OUT / "stream-time.svg", "ほとんどの注文は数秒で届き、一部は30〜120秒遅れる。店17の12時20分から35分の注文は12時35分30秒ごろにまとめて届いた")

    # 2. 届いた時刻で数えると
    truth = Wn.batch_totals(ev, 60)
    proc = Wn.batch_totals(ev, 60, "arrival_time")
    f = Fig(1000, 400, "1 分ごとの件数：注文した時刻で数える（正しい）と、届いた時刻で数える")
    ws = list(range(1140, 2220, 60))
    for i, w in enumerate(ws):
        x = 80 + i * 49
        for j, (v, col) in enumerate(((truth[w][0], C.TEAL), (proc.get(w, (0, 0))[0], C.CORAL))):
            h = v * 1.5
            f.rect(x + j * 18, 340 - h, 16, h, fill=col, stroke=col, rx=2)
        f.text(x + 17, 358, f"{w // 60}", size=9.5, color=C.GRAY_D)
    f.text(80, 378, "12 時 何分", size=9.5, anchor="start", color=C.GRAY_D)
    f.rect(700, 52, 14, 14, fill=C.TEAL, stroke=C.TEAL)
    f.text(720, 64, "注文した時刻", size=10.5, anchor="start")
    f.rect(820, 52, 14, 14, fill=C.CORAL, stroke=C.CORAL)
    f.text(840, 64, "届いた時刻", size=10.5, anchor="start")
    f.note(110, 52, 420, 44, "届いた時刻で数えると、12:20〜12:34 は少なく、12:35 が 102 件 → 137 件。\n店 17 の注文が、注文していない分にまとめて入る", size=10)
    f.save(OUT / "stream-proc.svg", "届いた時刻で数えると12時20分から34分が少なく、12時35分が102件から137件に増える")

    # 3. 待ち時間と正しさ
    f = Fig(1000, 340, "ウォーターマークの待ち時間：速さと正しさの引きかえ（1 分の窓 60 個）")
    rows = [(0, 0), (10, 0), (30, 0), (120, 0), (900, 0), (30, 900)]
    heads = ["待ち", "遅れの受けつけ", "捨てた注文", "正しい窓", "結果までの平均", "出し直し", "持つ窓の最大"]
    xs = [80, 200, 340, 470, 610, 760, 890]
    for x, h in zip(xs, heads):
        f.text(x, 64, h, size=11, weight="bold")
    for i, (d, lt) in enumerate(rows):
        p = S.run(ev, 60, d, lt)
        ok = S.accuracy(p.results(), truth)[0]
        y = 78 + i * 40
        fill = C.TEAL_L if ok == 60 else (C.CORAL_L if ok < 10 else C.MUSTARD_L)
        f.rect(30, y, 940, 32, fill=fill, stroke=C.GRAY, rx=3)
        vals = [f"{d} 秒", f"{lt} 秒", f"{len(p.late)} 件", f"{ok}/60", f"{S.first_emit_delay(p, 60):.0f} 秒",
                f"{sum(1 for x in p.emitted if x[4] == 'update')} 回", f"{p.max_state}"]
        for x, v in zip(xs, vals):
            f.text(x, y + 21, v, size=11.5, weight="bold" if i == 5 else "normal")
    f.save(OUT / "stream-tradeoff.svg", "待ち0秒は捨てる注文293件で正しい窓1個、900秒待つと全部正しいが結果まで約15分。30秒待ち900秒受けつけなら34秒で出し、135回出し直して全部正しい")


# ---------------------------------------------------------------- 007 ダッシュボードの見せ方
def l007():
    Ck = _mod(ANS / "A01-DATA-007/chartcheck.py", "chartcheck")
    Db = _mod(ANS / "A01-DATA-007/dashboard.py", "dashboard_sol")
    spec = Ck.load(ANS / "A01-DATA-007/experiment/yamada_dashboard.json")
    summ = Db.load(ANS / "A01-DATA-007/experiment/summary.json")
    bar = next(c for c in spec["charts"] if c["id"] == "region_bar")
    data = sorted(bar["data"], key=lambda x: -x[1])

    # 1. 棒の下を切ると
    f = Fig(1000, 380, "同じ地域別の売上：棒の下を 1,500 万円で切ると（左）、0 から描くと（右）")
    for k, (lo, title) in enumerate(((bar["y_min"], f"下を切る：北海道と関東の差が約 {Ck.lie_factor([v for _, v in data], bar['y_min']):.0f} 倍に大きく見える"),
                                     (0, "0 から：関東は北海道の約 7.7 倍（データのとおり）"))):
        x0 = 60 + k * 480
        f.text(x0 + 200, 70, title, size=11, weight="bold")
        hi = data[0][1]
        for i, (n, v) in enumerate(data):
            h = (v - lo) / (hi - lo) * 230
            f.rect(x0 + 10 + i * 56, 320 - h, 40, h, fill=C.CORAL if k == 0 else C.TEAL, stroke=C.WHITE)
            f.text(x0 + 30 + i * 56, 340, n, size=9.5)
        f.line(x0, 320, x0 + 400, 320, color=C.INK)
        f.text(x0 - 4, 324, f"{lo / 1e4:,.0f}万" if lo else "0", size=9.5, anchor="end", color=C.GRAY_D)
    f.save(OUT / "dash-truncated.svg", "棒の下を1500万円で切ると北海道と関東の差が約8倍に大きく見え、0から描くとデータのとおり約7.7倍")

    # 2. 山田さんのダッシュボードの見つかったもの
    found = Ck.check_dashboard(spec)
    ids = [c["id"] for c in spec["charts"]]
    f = Fig(1000, 400, "山田さんの 8 つのグラフを、9 つの決まりで確かめる")
    for j, r in enumerate(Ck.RULES):
        f.text(240 + j * 82, 70, r, size=9.5, weight="bold")
    for i, cid in enumerate(ids):
        y = 84 + i * 36
        f.rect(30, y, 940, 30, fill=C.WHITE if i % 2 else C.BOARD, stroke=C.GRAY, rx=2)
        f.text(40, y + 20, cid, size=11, anchor="start")
        for j, r in enumerate(Ck.RULES):
            if r in found.get(cid, []):
                f.circle(240 + j * 82, y + 15, 9, fill=C.CORAL, stroke=C.CORAL)
    f.text(500, 384, f"見つかったもの：{sum(len(v) for v in found.values())} 個（8 つのグラフのうち {len(found)} つ）", size=11, color=C.GRAY_D)
    f.save(OUT / "dash-findings.svg", "山田さんの8つのグラフのうち6つに、合わせて13個の問題が見つかった")

    # 3. 直したダッシュボード
    f = Fig(1000, 470, "直したダッシュボード：比べる相手のある数字・大きい順の棒・できごとの印")
    for i, k in enumerate(summ["kpis"]):
        d = Db.kpi(k)
        x = 40 + i * 315
        f.rect(x, 56, 295, 110, fill=C.WHITE, stroke=C.GRAY, rx=4)
        f.text(x + 14, 80, d["label"], size=11.5, anchor="start")
        f.text(x + 14, 116, d["value_text"], size=24, anchor="start", weight="bold")
        f.text(x + 14, 138, d["change_text"], size=10.5, anchor="start", color=C.GRAY_D)
        f.text(x + 14, 156, d["target_text"], size=10.5, anchor="start", color=C.TEAL if d["status"] == "ok" else C.GRAY_D)
    regs = sorted(((r["name"], r["sales"]) for r in summ["regions"]), key=lambda x: -x[1])
    f.text(40, 196, "地域別の売上（関東がいちばん多い）", size=11.5, anchor="start", weight="bold")
    for i, (n, v) in enumerate(regs):
        y = 208 + i * 34
        w = v / regs[0][1] * 280
        f.text(110, y + 18, n, size=11, anchor="end")
        f.rect(118, y + 4, w, 22, fill=C.TEAL if i == 0 else C.GRAY, stroke=C.WHITE)
        f.text(124 + w, y + 20, Db.fmt_jp(v, "円"), size=10.5, anchor="start")
    pts = summ["daily"]
    f.text(540, 196, "毎日の注文数", size=11.5, anchor="start", weight="bold")
    vals = [v for _, v in pts]
    lo, hi = min(vals) * 0.95, max(vals) * 1.03
    X = lambda i: 560 + i / (len(pts) - 1) * 400
    Y = lambda v: 440 - (v - lo) / (hi - lo) * 200
    f.path("M" + " L".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(pts)), stroke=C.TEAL, sw=2)
    days = [d for d, _ in pts]
    for e in summ["events"]:
        x = X(days.index(e["date"]))
        f.line(x, 226, x, 440, color=C.GRAY_D, dash="4,3")
        f.text(x + 4 if x < 860 else x - 4, 222, e["text"], size=10, anchor="start" if x < 860 else "end")
    f.save(OUT / "dash-fixed.svg", "直したダッシュボードは、前年比と目標を添えた3つの数字、強調した1本の大きい順の棒、キャンペーン開始の印がある折れ線")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
