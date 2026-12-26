"""12章の図を作る。 python 2-materials/tools/figs/ch12.py [レッスン番号...]"""

import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/12-ops/img"
ANS = ROOT / "2-materials/answers/advanced/ops"
WS = ROOT / "1-workspace/12-ops"


def _mod(path, name):
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 SLOとエラーバジェット
def l001():
    exp = ANS / "A01-OPS-001/experiment"
    S = _mod(ANS / "A01-OPS-001/sli.py", "sli")
    B = _mod(ANS / "A01-OPS-001/burn.py", "burn")
    rd = lambda n: [json.loads(x) for x in (exp / n).read_text(encoding="utf-8").splitlines()]
    cl, sv = rd("requests.jsonl"), [x for x in rd("server.jsonl") if x["status"] != "client_gone"]

    # 1. 言葉のつながり
    f = Fig(1000, 300, "SLI で測り、SLO で目標を決め、残りをエラーバジェットとして使う")
    items = [("SLI", "測るもの", "良いリクエスト ÷ 数えるリクエスト", C.TEAL_L, C.TEAL),
             ("SLO", "目標", "30 日で 99.9%", C.TEAL_L, C.TEAL),
             ("エラーバジェット", "失敗してよい量", "100% − 99.9% ＝ 0.1%", C.MUSTARD_L, C.MUSTARD),
             ("SLA", "約束（契約）", "守れなければ返金など", C.WHITE, C.GRAY_D)]
    for i, (a, b, c, fill, st) in enumerate(items):
        x = 30 + i * 240
        f.rect(x, 70, 210, 110, fill=fill, stroke=st)
        f.text(x + 105, 103, a, size=14, weight="bold")
        f.text(x + 105, 127, b, size=11, color=C.GRAY_D)
        f.text(x + 105, 155, c, size=10.5)
        if i < 3:
            f.arrow(x + 212, 125, x + 238, 125, color=C.GRAY_D)
    f.note(30, 205, 930, 70, f"30 日で 99.9% なら、全部が止まる障害は {S.allowed_downtime(0.999, 30):.1f} 分まで（99.99% なら {S.allowed_downtime(0.9999, 30):.2f} 分）。\n"
           "このレッスンの 30 日分のデータは約 2,808 万回。失敗してよいのは約 2 万 8 千回。SLA は SLO より緩くするのがふつう", size=11)
    f.save(OUT / "slo-terms.svg", "SLIで測り、SLOで目標を決め、100%からSLOを引いた分をエラーバジェットとして使う。SLAは守れないときの約束")

    # 2. どこで・何を数えるか
    av_all, av = S.sli(cl, {"exclude_paths": []}), S.sli(cl, {"exclude_paths": ["/healthz"]})
    lat = {"paths": ["/orders"], "max_ms": 300}
    lc, ls = S.sli(cl, lat), S.sli(sv, lat, "server_ms")
    rows = [("可用性：見回りも数える", av_all), ("可用性：見回りは数えない", av),
            ("注文の速さ：サーバーの記録で", ls), ("注文の速さ：利用者の側で", lc)]
    f = Fig(1000, 330, "同じ 60 秒の実験でも、SLI の決め方で数字が変わる")
    for i, (label, r) in enumerate(rows):
        y = 70 + i * 55
        f.text(330, y + 24, label, size=11.5, anchor="end")
        bad = 1 - r["ratio"]
        w = 560 * bad / 0.07
        f.rect(345, y + 6, w, 30, fill=C.CORAL_L, stroke=C.CORAL, rx=3)
        f.text(355 + w, y + 26, f"失敗 {100 * bad:.2f}%（{r['bad']} / {r['good'] + r['bad']}）", size=11, anchor="start")
    f.note(40, 290, 920, 30, "見回りは必ず成功するので、混ぜるとよく見える。サーバーの記録には、空くのを待った時間が入らない", size=10.5)
    f.save(OUT / "slo-where.svg", "見回りを数えると失敗が少なく見え、サーバーの記録で測ると速さの失敗が少なく見える。利用者の側で測ると、いちばん多い")

    # 3. 30 日の予算の減り方と知らせ
    ser = B.load_month(exp / "month.csv")
    inc = json.loads((exp / "incidents.json").read_text(encoding="utf-8"))
    cfg = json.loads((exp / "rules.json").read_text(encoding="utf-8"))
    total = sum(t for t, _ in ser)
    allowed = total * 0.001
    f = Fig(1000, 470, "30 日でエラーバジェットが減っていく様子と、知らせが鳴った時間")
    X = lambda m: 190 + m / 43200 * 740
    Y = lambda frac: 80 + (1 - frac) * 190
    for d in range(0, 31, 5):
        f.line(X(d * 1440), 75, X(d * 1440), 410, color=C.GRAY, dash="2,4")
        f.text(X(d * 1440), 428, f"{d} 日", size=10, color=C.GRAY_D)
    for inc_ in inc:
        f.rect(X(inc_["start"]), 75, max(2, X(inc_["start"] + inc_["minutes"]) - X(inc_["start"])), 335,
               fill=C.CORAL_L, stroke="none", rx=0, opacity=0.6)
    used, pts = 0, []
    for m, (t, b) in enumerate(ser):
        used += b
        if m % 60 == 0:
            pts.append(f"{X(m):.1f},{Y(1 - used / allowed):.1f}")
    f.path("M" + " L".join(pts), stroke=C.TEAL, sw=2.2)
    f.text(180, Y(1) + 4, "100%", size=9.5, anchor="end", color=C.GRAY_D)
    f.text(180, Y(0) + 4, "0%", size=9.5, anchor="end", color=C.GRAY_D)
    f.text(X(43200) - 4, Y(1 - used / allowed) - 10, f"残り {100 * (1 - used / allowed):.0f}%", size=11, anchor="end", color=C.TEAL, weight="bold")
    f.text(195, 72, "エラーバジェットの残り", size=10.5, anchor="start", color=C.TEAL)
    r = cfg["rules"]
    page = [x or y for x, y in zip(B.firing(ser, r["mw_page_1h"], 0.999), B.firing(ser, r["mw_page_6h"], 0.999))]
    lanes = [("10 分で 0.1% 超え", B.firing(ser, r["naive_10m"], 0.999), C.GRAY_D),
             ("ページ（1 時間・6 時間）", page, C.CORAL), ("チケット（3 日）", B.firing(ser, r["mw_ticket_3d"], 0.999), C.MUSTARD)]
    for i, (name, flags, col) in enumerate(lanes):
        y = 300 + i * 36
        f.text(180, y + 5, name, size=9.5, anchor="end")
        eps = B.episodes(flags)
        for a, b in eps:
            f.rect(X(a), y - 8, max(1.5, X(b) - X(a)), 16, fill=col, stroke="none", rx=1)
        f.text(X(43200) + 6, y + 5, f"{len(eps)} 回", size=10, anchor="start")
    f.text(500, 456, "赤い帯：仕込んだ障害（左から、大きな障害・短いまばたき・じわじわ続く失敗・夜の 2 時間・小さな失敗が 2 日）", size=10, color=C.GRAY_D)
    f.save(OUT / "slo-month.svg", "30日で予算は残り7%まで減った。10分の単純な決まりは279回鳴り、ページの組み合わせは5回、チケットは5回だった")

    # 4. 決まりごとの成績
    names = [("naive_10m", "10 分で 0.1% 超え"), ("burn_1h", "1 時間で 14.4 倍"), ("mw_page_1h", "1 時間＋5 分で 14.4 倍"),
             ("mw_page_6h", "6 時間＋30 分で 6 倍"), ("mw_ticket_3d", "3 日＋6 時間で 1 倍（チケット）")]
    f = Fig(1000, 380, "知らせの決まりを、30 日分で試した（数字は、気づくまでの分。－は鳴らなかった）")
    cols = [i["name"] for i in inc]
    for j, c in enumerate(cols):
        f.text(370 + j * 105, 70, c, size=9.5, weight="bold")
        f.text(370 + j * 105, 86, {"page": "人を呼ぶべき", "ticket": "チケットでよい", "none": "鳴らなくてよい"}[inc[j]["expect"]], size=9, color=C.GRAY_D)
    f.text(910, 78, "うその知らせ", size=9.5, weight="bold")
    for i, (k, label) in enumerate(names):
        y = 100 + i * 50
        sc = B.score(B.episodes(B.firing(ser, r[k], 0.999)), inc)
        f.text(300, y + 24, label, size=11, anchor="end")
        for j, c in enumerate(cols):
            d = sc["detected"][c]
            exp_ = inc[j]["expect"]
            if k == "mw_ticket_3d":
                good = (d is None) if exp_ == "none" else (d is not None or exp_ == "page")
            else:
                good = (d is not None) == (exp_ == "page")
            f.rect(320 + j * 105, y + 6, 100, 30, fill=C.TEAL_L if good else C.WHITE, stroke=C.TEAL if good else C.GRAY, rx=3)
            f.text(370 + j * 105, y + 26, "－" if d is None else f"{d} 分", size=10.5, mono=True)
        fl = sc["false"]
        f.text(910, y + 26, f"{fl}", size=12, weight="bold", color=C.CORAL if fl else C.TEAL)
    f.note(40, 352 - 6, 920, 30, "緑：ねらいどおり。1 時間と 6 時間の2つを人を呼ぶ知らせに、3 日をチケットにすると、うその知らせ 0 で、3 つの大きな障害に気づけた", size=10)
    f.save(OUT / "slo-rules.svg", "10分の単純な決まりはうその知らせが154回。窓を2つ組み合わせたバーンレートの決まりは、うその知らせ0で、人を呼ぶべき3つの障害に気づいた")


# ---------------------------------------------------------------- 002 OpenTelemetryと分散トレーシング
def l002():
    exp = ANS / "A01-OPS-002/experiment"
    T = _mod(ANS / "A01-OPS-002/trace.py", "trace_sol")
    Sm = _mod(ANS / "A01-OPS-002/sampling.py", "sampling_sol")
    sp = T.load(exp / "spans.jsonl")
    tr = T.traces(sp)

    # 1. つながり方
    f = Fig(1000, 380, "traceparent ヘッダーで、5 つのサービスのスパンを 1 本のトレースにつなぐ")
    pos = {"gateway": (40, 120), "order": (250, 120), "inventory": (460, 75), "payment": (460, 205), "pricing": (720, 75)}
    for name, (x, y) in pos.items():
        fill = C.CORAL_L if name == "pricing" else (C.MUSTARD_L if name == "payment" else C.TEAL_L)
        st = C.CORAL if name == "pricing" else (C.MUSTARD if name == "payment" else C.TEAL)
        f.rect(x, y, 170, 70, fill=fill, stroke=st)
        f.text(x + 85, y + 30, name, size=14, weight="bold", mono=True)
        f.text(x + 85, y + 52, {"payment": "本物の OpenTelemetry SDK", "pricing": "別のトレースになる"}.get(name, "手作りのトレーサー"), size=10, color=C.GRAY_D)
    f.arrow(212, 155, 248, 155, color=C.TEAL)
    f.arrow(422, 145, 458, 115, color=C.TEAL)
    f.arrow(422, 165, 458, 235, color=C.TEAL)
    f.arrow(632, 110, 718, 110, color=C.CORAL, dash="5,4", label="付け忘れ", label_size=10)
    f.text(40, 305, "traceparent:  00-4bf92f35…（trace-id 32 桁）-00f067aa…（親の span-id 16 桁）-01（記録する印）", size=11.5, anchor="start", mono=True)
    f.note(40, 325, 920, 30, "同じ trace-id を受け取ったスパンだけが 1 本につながる。1 か所でも渡し忘れると、その先は別のトレースになる（pricing が 300 本）", size=10.5)
    f.save(OUT / "trace-propagation.svg", "gatewayからorder、inventoryとpaymentへtraceparentで渡るが、inventoryがpricingに渡し忘れ、pricingは別のトレースになる")

    # 2. いちばん遅いトレースの滝の図
    tid, total = T.slowest(sp, 1)[0]
    t = sorted(tr[tid], key=lambda s: s["start_ns"])
    kids = T.children(t)
    order_ = []

    def walk(s, d):
        order_.append((s, d))
        for c in sorted(kids[s["span_id"]], key=lambda c: c["start_ns"]):
            walk(c, d + 1)
    walk(T.root(t), 0)
    shown = [(s, d) for s, d in order_ if not (s["name"] == "db: select stock" and s["attrs"].get("item", 0) not in (0, 1, 11))]
    t0 = T.root(t)["start_ns"]
    rowh = 22
    H = 90 + rowh * (len(shown) + 1) + 60
    f = Fig(1000, H, f"いちばん遅かった注文（{total:.0f}ms）の滝の図：どこで時間を使ったか")
    X = lambda ns: 380 + (ns - t0) / 1e6 / total * 530
    cols = {"gateway": C.GRAY_D, "order": C.TEAL, "inventory": C.TEAL, "payment": C.MUSTARD, "pricing": C.CORAL}
    y = 70
    for s, d in shown:
        label = f"{s['service']}: {s['name']}"
        f.text(30 + d * 14, y + 14, label, size=10, anchor="start", mono=True)
        w = max(1.5, X(s["end_ns"]) - X(s["start_ns"]))
        f.rect(X(s["start_ns"]), y + 3, w, 15, fill=cols[s["service"]], stroke="none", rx=2)
        if s["name"] in ("fraud check",) or (s["name"] == "GET /order"):
            f.text(X(s["end_ns"]) + 5, y + 15, f"{T.ms(s):.0f}ms", size=10, anchor="start")
        y += rowh
        if s["name"] == "db: select stock" and s["attrs"].get("item") == 1:
            f.text(30 + d * 14, y + 14, "…（同じ問い合わせがあと 9 回）", size=10, anchor="start", color=C.GRAY_D)
            y += rowh
    f.note(30, y + 10, 940, 36, "不正チェック（fraud check）が 507ms でほとんど。在庫は品物 12 個を 1 つずつ DB に聞いている（N+1）。\n"
           "call pricing の中身は見えない（pricing が別のトレースになっているため）", size=10.5)
    f.save(OUT / "trace-waterfall.svg", "いちばん遅い注文は655ms。うち不正チェックが507ms。在庫は12回DBに問い合わせていた。pricingの中身はつながっていない")

    # 3. サンプリング
    rows = []
    for r in (0.1, 0.01):
        for kind, kept in (("始まりで決める", Sm.head_sample(tr, r)), ("後で決める", Sm.tail_sample(tr, r, 300))):
            rows.append((f"{kind}（{int(r * 100)}%）", Sm.evaluate(kept, tr, 300)))
    f = Fig(1000, 330, "同じくらいの割合で残しても、残るトレースの中身が違う")
    heads = [("残したスパン", "spans_pct", None), ("失敗のトレース", "errors", 9), ("遅い（300ms 以上）", "slow", 32)]
    for j, (h, _, _) in enumerate(heads):
        f.text(400 + j * 200, 70, h, size=11.5, weight="bold")
    for i, (label, ev) in enumerate(rows):
        y = 90 + i * 50
        f.text(280, y + 24, label, size=11.5, anchor="end")
        for j, (h, key, tot) in enumerate(heads):
            x = 310 + j * 200
            if key == "spans_pct":
                frac, txt = ev[key] / 100, f"{ev[key]}%"
            else:
                frac, txt = ev[key][0] / ev[key][1], f"{ev[key][0]} / {ev[key][1]}"
            f.rect(x, y + 8, 180, 26, fill=C.WHITE, stroke=C.GRAY, rx=3)
            col = C.TEAL if (key == "spans_pct" or frac == 1) else C.CORAL
            f.rect(x, y + 8, max(2, 180 * frac), 26, fill=col, stroke="none", rx=3, opacity=0.55)
            f.text(x + 90, y + 26, txt, size=11, weight="bold")
    f.note(40, 296, 920, 28, "後で決める方法は、トレースが全部そろうまでスパンを持っておく必要がある（この実験では、2 秒待つと最大 1,362 個）", size=10.5)
    f.save(OUT / "trace-sampling.svg", "始まりで決めると、10%で失敗9本中2本、1%で0本しか残らない。後で決めると、失敗も遅いものも全部残る")


# ---------------------------------------------------------------- 003 ヒストグラムと分位点
def l003():
    import math
    exp = ANS / "A01-OPS-003/experiment"
    H = _mod(ANS / "A01-OPS-003/histogram.py", "histogram_sol")
    E = _mod(ANS / "A01-OPS-003/exphist.py", "exphist_sol")
    lat = [json.loads(x) for x in (exp / "latency.jsonl").read_text(encoding="utf-8").splitlines()]
    v = [x["ms"] / 1000 for x in lat]
    rd = lambda k, n: H.parse_metrics((exp / f"metrics-{k}.txt").read_text(encoding="utf-8"), n)
    summ = {k: rd(k, "menu_request_summary_seconds")["quantiles"][0.99] for k in "abc"}
    merged = H.merge(*[rd(k, "menu_request_seconds")["buckets"] for k in "abc"])
    COARSE = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
    SLO = [0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.45, 0.6, 1.0, 2.5]
    eh = E.ExpHist()
    for x in v:
        eh.record(x)
    true99 = H.exact_quantile(v, 0.99)

    # 1. p99 の出し方の比べ
    rows = [("本当の p99（6,000 回を並べた）", true99, C.TEAL),
            ("3 台のサマリーの p99 を平均", sum(summ.values()) / 3, C.CORAL),
            ("3 台のサマリーの p99 のいちばん大きいもの", max(summ.values()), C.CORAL),
            ("ヒストグラムを足して見積もる（今の区切り）", H.quantile(0.99, merged), C.MUSTARD),
            ("区切りを 300ms のまわりに足して見積もる", H.quantile(0.99, H.from_values(v, SLO)), C.MUSTARD),
            ("指数ヒストグラム（scale 4、104 個）", eh.quantile(0.99), C.TEAL),
            ("（参考）平均の時間", sum(v) / len(v), C.GRAY_D)]
    f = Fig(1000, 440, "同じ 6,000 回の記録から「p99」を出しても、出し方でこれだけ違う")
    for i, (label, val, col) in enumerate(rows):
        y = 70 + i * 48
        f.text(370, y + 24, label, size=11.5, anchor="end")
        w = 520 * val / 0.72
        f.rect(385, y + 8, w, 26, fill=col, stroke="none", rx=3, opacity=0.7)
        f.text(392 + w, y + 27, f"{val * 1000:.1f}ms", size=11.5, anchor="start", weight="bold")
    f.line(385 + 520 * true99 / 0.72, 70, 385 + 520 * true99 / 0.72, 352, color=C.TEAL, dash="4,3")
    f.note(40, 400, 920, 30, "分位点は平均できない。足してよいのはヒストグラム（バケツの数）。見積もりの正しさは区切りの細かさで決まる", size=10.5)
    f.save(OUT / "hist-p99.svg", "本当のp99は123.8ms。サマリーのp99の平均は303.1ms、足したヒストグラムは201.2ms、区切りを足すと137.3ms、指数ヒストグラムは122.4ms")

    # 2. 区切りと直線の見積もり
    f = Fig(1000, 400, "バケツの中は「均等」と考えて見積もる：区切りが粗いと、p99 が大きくずれる")
    X = lambda s: 70 + (math.log10(max(s, 0.008)) - math.log10(0.008)) / (math.log10(1.2) - math.log10(0.008)) * 880
    fine = [0.008 * (1.2 / 0.008) ** (i / 60) for i in range(61)]
    cnt = [sum(1 for x in v if fine[i] < x <= fine[i + 1]) for i in range(60)]
    mx = max(cnt)
    for i, c in enumerate(cnt):
        h = 150 * (math.log1p(c) / math.log1p(mx))
        f.rect(X(fine[i]), 230 - h, X(fine[i + 1]) - X(fine[i]) - 1, h, fill=C.TEAL_L, stroke="none", rx=0)
    f.line(70, 230, 950, 230, color=C.INK)
    for t in (0.01, 0.03, 0.1, 0.3, 1.0):
        f.text(X(t), 248, f"{t * 1000:.0f}ms", size=10, color=C.GRAY_D)
    for b in COARSE[:-1]:
        f.line(X(b), 75, X(b), 230, color=C.MUSTARD, sw=1.4, dash="5,3")
    for b in SLO[:-1]:
        f.line(X(b), 232, X(b), 262, color=C.CORAL, sw=1.4)
    f.text(70, 72, "黄の点線：今の区切り", size=10.5, anchor="start", color=C.MUSTARD)
    f.text(70, 280, "赤の短い線：300ms のまわりに足した区切り", size=10.5, anchor="start", color=C.CORAL)
    f.text(X(0.6), 110, "c の止まる遅さ", size=10.5, color=C.GRAY_D)
    for val, col, lab, yy in ((true99, C.TEAL, "本当", 300), (H.quantile(0.99, H.from_values(v, COARSE)), C.MUSTARD, "今の区切り", 322), (H.quantile(0.99, H.from_values(v, SLO)), C.CORAL, "足した区切り", 344)):
        f.circle(X(val), yy, 5, fill=col, stroke=col)
        f.text(X(val) + 10, yy + 4, f"p99：{lab} {val * 1000:.0f}ms", size=10.5, anchor="start")
    f.note(40, 360, 920, 30, "100〜250ms のバケツには 85 回が入っている。その中で均等と考えるので、p99 は 204ms と見積もられる（本当は 124ms）。縦は数の対数", size=10)
    f.save(OUT / "hist-buckets.svg", "時間の分布と区切り。今の区切りでは100〜250msが1つのバケツで、p99は204msと見積もられる。区切りを足すと137msに近づく")

    # 3. 指数ヒストグラム
    f = Fig(1000, 330, "指数ヒストグラム：scale を 1 上げると、バケツは 2 倍、誤差の上限は約半分")
    heads = ["scale", "区切りの比", "バケツの数", "誤差の上限", "p99", "本当との差"]
    xs = [120, 250, 390, 530, 670, 820]
    for x, h in zip(xs, heads):
        f.text(x, 72, h, size=11.5, weight="bold")
    for i, sc in enumerate((1, 2, 3, 4, 5)):
        h = E.ExpHist(max_size=10 ** 6, max_scale=sc)
        for x in v:
            h.record(x)
        p = h.quantile(0.99)
        y = 90 + i * 38
        fill = C.TEAL_L if sc == 4 else C.WHITE
        f.rect(60, y, 860, 32, fill=fill, stroke=C.GRAY, rx=4)
        vals = [str(sc), f"{E.base(sc):.3f}", str(h.buckets()), f"{E.max_relative_error(sc) * 100:.1f}%", f"{p * 1000:.1f}ms", f"{(p - true99) / true99 * 100:+.1f}%"]
        for x, t in zip(xs, vals):
            f.text(x, y + 21, t, size=11.5, mono=True)
    f.note(60, 285, 860, 32, "バケツの数の上限が 160（OpenTelemetry の初期値）なら、この記録では scale 4 になる。3 台を足しても scale 4・104 個で、同じ答えになった", size=10.5)
    f.save(OUT / "hist-exp.svg", "scale 1から5でバケツは14から208個、誤差の上限は17.2%から1.1%。上限160個ならscale 4で、p99は122.4ms")


# ---------------------------------------------------------------- 004 負荷試験とキャパシティ
def l004():
    exp = ANS / "A01-OPS-004/experiment"
    Lt = _mod(ANS / "A01-OPS-004/loadtest.py", "loadtest")
    Cp = _mod(ANS / "A01-OPS-004/capacity.py", "capacity_sol")
    rd = lambda n: Lt.load(exp / f"{n}.jsonl")
    st = Lt.steps(rd("client-ramp"), 8)

    # 1. 量を上げたとき
    f = Fig(1000, 400, "送る量を上げても、さばける量は 1 秒に約 163 件で止まり、遅さが急に伸びる")
    X = lambda r: 90 + (r - 0) / 320 * 360
    for k, (x0, title) in enumerate(((0, "さばけた量（1 秒あたり）"), (500, "p99（成功したもの）"))):
        f.text(x0 + 90, 70, title, size=11.5, anchor="start", weight="bold")
        f.line(x0 + 90, 320, x0 + 460, 320, color=C.INK)
        f.line(x0 + 90, 90, x0 + 90, 320, color=C.INK)
        for r in (0, 100, 200, 300):
            f.text(x0 + X(r), 338, str(r), size=10, color=C.GRAY_D)
        f.text(x0 + 275, 360, "送った量（1 秒あたり）", size=10.5, color=C.GRAY_D)
    Y1 = lambda v: 320 - v / 320 * 230
    f.line(X(0), Y1(0), X(320), Y1(320), color=C.GRAY, dash="4,4")
    f.text(X(300), Y1(300) - 6, "送った分すべて", size=9.5, color=C.GRAY_D, anchor="end")
    pts = " L".join(f"{X(s['rate']):.1f},{Y1(s['throughput']):.1f}" for s in st)
    f.path("M" + pts, stroke=C.TEAL, sw=2.4)
    for s in st:
        f.circle(X(s["rate"]), Y1(s["throughput"]), 3.5, fill=C.TEAL, stroke=C.TEAL)
        if s["shed"]:
            top = Y1(s["throughput"] + s["shed"] / 8)
            f.rect(X(s["rate"]) - 4, top, 8, Y1(s["throughput"]) - top, fill=C.CORAL_L, stroke=C.CORAL, rx=1)
    f.text(X(300) + 8, Y1(250), "断った", size=10, anchor="start", color=C.CORAL)
    for v in (100, 200, 300):
        f.text(84, Y1(v) + 4, str(v), size=9.5, anchor="end", color=C.GRAY_D)
    Y2 = lambda v: 320 - v / 360 * 230
    f.line(500 + X(0), Y2(300), 500 + X(320), Y2(300), color=C.CORAL, dash="5,4")
    f.text(500 + X(5), Y2(300) - 6, "SLO 300ms", size=10, anchor="start", color=C.CORAL)
    pts = " L".join(f"{500 + X(s['rate']):.1f},{Y2(s['p99']):.1f}" for s in st)
    f.path("M" + pts, stroke=C.MUSTARD, sw=2.4)
    for s in st:
        f.circle(500 + X(s["rate"]), Y2(s["p99"]), 3.5, fill=C.MUSTARD, stroke=C.MUSTARD)
    for v in (100, 200, 300):
        f.text(584, Y2(v) + 4, str(v), size=9.5, anchor="end", color=C.GRAY_D)
    f.note(90, 372 - 4, 870, 26, "150 件までは p99 約 80ms。160 件で 181ms、175 件からは待ちの上限 40 で断り始め、p99 は約 320ms で横ばい", size=10.5)
    f.save(OUT / "load-ramp.svg", "送る量を50から300件に上げると、さばける量は約163件で止まり、p99は150件まで約80ms、175件から約320msになった")

    # 2. 閉じた型と開いた型
    f = Fig(1000, 410, "同じ止まり方でも、返事を待って送る方法（閉じた型）では、遅さが見えにくい")
    for k, (name, label, col) in enumerate((("client-closed", "閉じた型：8 人が返事を待ってから次を送る", C.TEAL), ("client-open", "開いた型：同じ量を決まった間隔で送る", C.CORAL))):
        y0 = 70 + k * 150
        rows = rd(name)
        f.text(60, y0, label, size=11.5, anchor="start", weight="bold")
        X2 = lambda t: 110 + t / 30000 * 840
        Y = lambda v: y0 + 120 - min(v, 1500) / 1500 * 100
        srv = rd(name.replace("client", "server"))
        for st0 in sorted({round(min(x["start_ms"] for x in srv if x["end_ms"] - x["start_ms"] > 300 and abs(x["start_ms"] - c) < 5000) / 100) * 100
                           for c in [x["start_ms"] for x in srv if x["end_ms"] - x["start_ms"] > 300]}):
            f.rect(X2(st0), y0 + 18, X2(st0 + 1000) - X2(st0), 102, fill=C.GRAY, stroke="none", rx=0, opacity=0.25)
        for r in rows:
            if r["status"] == 200:
                f.circle(X2(r["intended_ms"]), Y(Lt.latency(r)), 1.3, fill=col, stroke=col)
        for v in (0, 500, 1000):
            f.text(100, Y(v) + 4, f"{v}ms", size=9, anchor="end", color=C.GRAY_D)
    om = Cp.omission(rd("client-closed"), rd("client-open"))
    f.note(60, 368, 890, 30, f"灰色：サーバーが 1 秒止まった時間。閉じた型は p99 {om['closed']['q']}ms（500ms 超え {om['closed']['slow']} 件）、"
           f"開いた型は p99 {om['open']['q']}ms（{om['open']['slow']} 件）。止まった間、閉じた型は送るのも止めている", size=10.5)
    f.save(OUT / "load-omission.svg", "閉じた型はp99 89.1msで遅いものは24件。開いた型は同じ量でp99 982.8ms、遅いものは282件")

    # 3. 式と実測
    s = rd("server-ramp")
    base = [x for x in s if x["arrive_ms"] < 4 * 8000 and x["status"] == 200]
    svc = [x["end_ms"] - x["start_ms"] for x in base]
    cs2 = Cp.scv(svc)
    mu = 1000 / (sum(svc) / len(svc))
    f = Fig(1000, 330, "待つ時間の平均：式の予想と、実際に測った値")
    heads = ["送った量", "M/M/c の式", "ばらつきを入れた式", "実測"]
    xs = [170, 390, 610, 830]
    for x, h in zip(xs, heads):
        f.text(x, 72, h, size=11.5, weight="bold")
    for i, (r, idx) in enumerate(((50, 0), (100, 1), (125, 2), (150, 3))):
        a, b = idx * 8000 + 1000, (idx + 1) * 8000
        y = 88 + i * 40
        f.rect(60, y, 880, 32, fill=C.WHITE, stroke=C.GRAY, rx=4)
        vals = [f"{r} 件/秒", f"{Cp.mmc_wait_ms(4, r, mu):.1f}ms", f"{Cp.gg_wait_ms(4, r, mu, 0, cs2):.1f}ms", f"{Cp.measured_wait_ms(s, a, b):.1f}ms"]
        for x, t in zip(xs, vals):
            f.text(x, y + 21, t, size=12, mono=True)
    f.note(60, 260, 880, 48, f"M/M/c は「でたらめな間隔で着き、処理の時間も大きくばらつく」と考える式。この実験は等しい間隔で送り、処理のばらつきも小さい（{cs2:.2f}）。\n"
           "その分を掛けて直すと、実測に近づく。本番の着き方はもっとばらつくので、等しい間隔の試験は待ちを少なく見せる", size=10.5)
    f.save(OUT / "load-model.svg", "150件のとき、M/M/cの式は90.6ms、ばらつきを入れた式は7.7ms、実測は9.3ms")


# ---------------------------------------------------------------- 005 カオスエンジニアリング
def l005():
    exp = ANS / "A01-OPS-005/experiment"
    Ch = _mod(ANS / "A01-OPS-005/chaos.py", "chaos_sol")
    Rs = _mod(ANS / "A01-OPS-005/resilience.py", "resilience_sol")
    cl, fr = Ch.load(exp / "client.jsonl"), Ch.load(exp / "frontend.jsonl")
    sm = Ch.summarize(cl)
    hy = Ch.hypothesis(sm)

    # 1. 実験の手順
    f = Fig(1000, 300, "カオスエンジニアリングの 1 回の実験：仮説を立てて、崩れないかを確かめる")
    steps = [("1 ふだんの状態", "測れる数字で決める", "良いリクエスト（200 で\n300ms 以内）が 99% 以上"),
             ("2 仮説", "壊しても続くと考える", "b を止めても・遅くしても\n99% 以上を保つ"),
             ("3 本物の出来事", "影響の範囲を小さく", "8〜16 秒だけ、1 台だけ\n止める・遅くする・500"),
             ("4 崩れないか", "比べて確かめる", "崩れたら、弱いところが\n見つかったということ")]
    for i, (a, b, c) in enumerate(steps):
        x = 30 + i * 240
        f.rect(x, 70, 210, 160, fill=C.TEAL_L if i < 3 else C.MUSTARD_L, stroke=C.TEAL if i < 3 else C.MUSTARD)
        f.text(x + 105, 100, a, size=14, weight="bold")
        f.text(x + 105, 124, b, size=11, color=C.GRAY_D)
        for j, line in enumerate(c.split("\n")):
            f.text(x + 105, 165 + j * 20, line, size=11)
        if i < 3:
            f.arrow(x + 212, 150, x + 238, 150, color=C.GRAY_D)
    f.note(30, 248, 930, 34, "Principles of Chaos の 4 つの手順を、このレッスンの実験に当てはめたもの。止める条件（失敗が増えたらすぐ戻す）も先に決める", size=10.5)
    f.save(OUT / "chaos-steps.svg", "ふだんの状態を数字で決め、壊しても続くと仮説を立て、範囲を小さく壊して、崩れないかを確かめる")

    # 2. 結果の表
    exps = [("kill_b", "b を止める"), ("slow_b", "b を 800ms 遅く"), ("error_b", "b が 500 を返す"), ("recs_down", "おすすめを止める")]
    f = Fig(1000, 330, "壊した 8 秒間の、良いリクエストの割合（目標 99%）")
    for j, (_, lab) in enumerate(exps):
        f.text(360 + j * 160, 72, lab, size=11.5, weight="bold")
    for i, (cfg, lab, sub) in enumerate((("naive", "素朴な作り方", "タイムアウト 5 秒・再試行なし\nおすすめが失敗したらページも失敗"), ("resilient", "守りを入れた作り方", "タイムアウト 250ms・別の台に 1 回\nブレーカー・おすすめなしでも返す"))):
        y = 95 + i * 95
        f.text(270, y + 28, lab, size=13, anchor="end", weight="bold")
        for j, line in enumerate(sub.split("\n")):
            f.text(270, y + 48 + j * 15, line, size=9.5, anchor="end", color=C.GRAY_D)
        for j, (e, _) in enumerate(exps):
            v = sm[(cfg, e, "fault")]
            ok = hy[(cfg, e)]
            x = 290 + j * 160
            f.rect(x, y + 8, 140, 64, fill=C.TEAL_L if ok else C.CORAL_L, stroke=C.TEAL if ok else C.CORAL, rx=6)
            f.text(x + 70, y + 38, f"{100 * v['good_rate']:.1f}%", size=16, weight="bold")
            extra = f"p99 {v['p99']:.0f}ms" if v["p99"] else "全部 502"
            if v["degraded"]:
                extra = f"おすすめなし {v['degraded']} 件"
            f.text(x + 70, y + 60, extra, size=10, color=C.GRAY_D)
    f.note(40, 290, 920, 30, "赤：仮説が崩れた。守りを入れても、b を遅くした実験では 98.75%（250ms 待ってから再試行するので、300ms を超えた）", size=10.5)
    f.save(OUT / "chaos-results.svg", "素朴な作り方は4つとも仮説が崩れた。守りを入れた作り方は、遅くした実験だけ98.75%で崩れ、ほかは100%")

    # 3. ブレーカーの動き
    f = Fig(1000, 400, "b を遅くした実験：守りを入れた作り方では、ブレーカーが b を外し、2 秒ごとに 1 件だけ試す")
    X = lambda t: 90 + t / 24000 * 860
    rows_n = [r for r in cl if r["config"] == "naive" and r["exp"] == "slow_b"]
    rows_r = [r for r in cl if r["config"] == "resilient" and r["exp"] == "slow_b"]
    for k, (rows, lab, col, y0) in enumerate(((rows_n, "素朴な作り方", C.CORAL, 70), (rows_r, "守りを入れた作り方", C.TEAL, 200))):
        f.text(90, y0, lab, size=11.5, anchor="start", weight="bold")
        f.rect(X(8000), y0 + 10, X(16000) - X(8000), 100, fill=C.GRAY, stroke="none", rx=0, opacity=0.2)
        Y = lambda v: y0 + 110 - min(v, 1000) / 1000 * 95
        f.line(X(0), Y(300), X(24000), Y(300), color=C.MUSTARD, dash="4,3")
        for r in rows:
            f.circle(X(r["t_ms"]), Y(r["ms"]), 1.4, fill=col, stroke=col)
        for v in (0, 300, 1000):
            f.text(84, Y(v) + 4, f"{v}", size=9, anchor="end", color=C.GRAY_D)
    tl = Rs.breaker_timeline(fr, "slow_b")
    y = 335
    f.text(90, y - 8, "b のブレーカー", size=10.5, anchor="start", weight="bold")
    f.rect(X(0), y, X(tl["first_skip"]) - X(0), 14, fill=C.TEAL_L, stroke="none", rx=2)
    f.rect(X(tl["first_skip"]), y, X(tl["recovered_at"]) - X(tl["first_skip"]), 14, fill=C.CORAL_L, stroke="none", rx=2)
    f.rect(X(tl["recovered_at"]), y, X(24000) - X(tl["recovered_at"]), 14, fill=C.TEAL_L, stroke="none", rx=2)
    for t, res in tl["trials"]:
        f.circle(X(t), y + 7, 5, fill=C.TEAL if res == "ok" else C.CORAL, stroke=C.INK)
    f.text(X(tl["first_skip"]) + 4, y + 30, "開（b を飛ばす）。丸は半開で試した 1 件", size=10, anchor="start", color=C.GRAY_D)
    for t in (0, 8000, 16000, 24000):
        f.text(X(t), 388, f"{t // 1000} 秒", size=10, color=C.GRAY_D)
    f.save(OUT / "chaos-breaker.svg", "素朴な作り方は3件に1件が800ms以上。守りを入れた作り方は、最初の数件だけ300ms近くになり、その後ブレーカーがbを飛ばした")


# ---------------------------------------------------------------- 006 インシデントの指揮
def l006():
    exp = ANS / "A01-OPS-006/experiment"
    I = _mod(ANS / "A01-OPS-006/incident.py", "incident_sol")
    data = {t: (I.load(exp / f"events_{t}.jsonl"), I.load(exp / f"metrics_{t}.jsonl")) for t in "AB"}

    # 1. 役割
    f = Fig(1000, 360, "インシデントの役割：指揮をする人は、直さない。全体を持ち、決めて、任せる")
    f.rect(370, 70, 260, 90, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(500, 102, "指揮（インシデントコマンダー）", size=13.5, weight="bold")
    f.text(500, 126, "全体の状況を持つ・役割を決める", size=10.5)
    f.text(500, 144, "決める・引き継ぐ。自分では直さない", size=10.5)
    roles = [(40, "作業（ops）", "システムを変えるのは\nこの人たちだけ"), (290, "連絡（comms）", "関係者に、決まった\n間隔で状況を知らせる"),
             (540, "記録（scribe）", "時刻と、決めたこと・\nしたことを書き残す"), (790, "専門家・業者", "呼ばれて調べる。\n作業の人に伝える")]
    for x, a, b in roles:
        f.rect(x, 220, 200, 100, fill=C.TEAL_L, stroke=C.TEAL)
        f.text(x + 100, 250, a, size=13, weight="bold")
        for j, line in enumerate(b.split("\n")):
            f.text(x + 100, 276 + j * 18, line, size=10.5)
        f.line(500, 160, x + 100, 220, color=C.GRAY_D)
    f.text(500, 350, "Google の SRE の本の 4 つの役割（指揮・作業・連絡・計画）と、PagerDuty の記録・専門家の役割を合わせたもの", size=10, color=C.GRAY_D)
    f.save(OUT / "ic-roles.svg", "指揮をする人を中心に、作業・連絡・記録・専門家の役割を分ける。システムを変えるのは作業の人だけ")

    # 2. 時間の流れ
    f = Fig(1000, 440, "同じ障害を、2 つのチームが対応した：失敗の割合と、したこと")
    X = lambda t: 90 + t / 80 * 860
    marks = {"ack": ("受", C.INK), "declare": ("宣", C.MUSTARD), "update": ("知", C.TEAL), "change": ("変", C.CORAL),
             "escalate": ("呼", C.GRAY_D), "handoff": ("引", C.MUSTARD), "resolve": ("解", C.INK)}
    for k, (t, lab) in enumerate((("A", "チーム A：宣言なし・役割なし"), ("B", "チーム B：宣言して役割を分けた"))):
        ev, me = data[t]
        y0 = 70 + k * 170
        f.text(90, y0, lab, size=12, anchor="start", weight="bold")
        Y = lambda r: y0 + 110 - r * 85
        pts = [f"{X(m['t_min']):.1f},{Y(m['failed'] / m['requests']):.1f}" for m in me]
        f.path("M" + f"{X(0):.1f},{Y(0):.1f} L" + " L".join(pts) + f" L{X(me[-1]['t_min']):.1f},{Y(0):.1f} Z", fill=C.CORAL_L, stroke=C.CORAL, sw=1.2)
        f.line(X(0), Y(0), X(80), Y(0), color=C.INK)
        f.text(84, Y(1) + 4, "100%", size=9, anchor="end", color=C.GRAY_D)
        f.text(84, Y(0.35) + 4, "35%", size=9, anchor="end", color=C.GRAY_D)
        lastx = {}
        for e in ev:
            if e["kind"] not in marks:
                continue
            ch, col = marks[e["kind"]]
            x = X(e["t_min"])
            row = 0
            while abs(lastx.get(row, -99) - x) < 16:
                row += 1
            lastx[row] = x
            f.circle(x, y0 + 128 + row * 18, 8, fill=C.WHITE, stroke=col)
            f.text(x, y0 + 132 + row * 18, ch, size=9.5, color=col, weight="bold")
    for t in range(0, 81, 10):
        f.text(X(t), 425, f"{t} 分", size=9.5, color=C.GRAY_D)
    f.text(950, 425, "", size=9)
    f.note(560, 52, 390, 26, "受：受けた 宣：宣言 知：知らせ 変：変えた 呼：呼んだ 引：引継ぎ 解：解決", size=9.5)
    f.save(OUT / "ic-timeline.svg", "チームAは2回むだな変更をして68分で止まり、知らせは解決のあとの1回。チームBは宣言して19分で止まり、知らせを4回出した")

    # 3. 比べ
    rows = []
    for t in "AB":
        ev, me = data[t]
        kt, im, ug = I.key_times(ev, me), I.impact(me), I.update_gaps(ev)
        rows.append((t, kt, im, ug, len(I.freelancing(ev)), len(I.ineffective(ev, me))))
    f = Fig(1000, 260, "数字で比べる（時刻は、影響が始まった 14:02 からの分）")
    heads = ["", "受けた", "止まった", "解決", "失敗した決済", "予算の消費", "知らせの最長の間", "勝手な変更"]
    xs = [70, 190, 290, 380, 500, 630, 770, 900]
    for x, h in zip(xs, heads):
        f.text(x, 72, h, size=11, weight="bold")
    for i, (t, kt, im, ug, fl, _) in enumerate(rows):
        y = 90 + i * 50
        f.rect(30, y, 940, 40, fill=C.CORAL_L if t == "A" else C.TEAL_L, stroke=C.GRAY, rx=4)
        vals = [f"チーム {t}", f"{kt['ack']} 分", f"{kt['mitigate']} 分", f"{kt['resolve']} 分", f"{im['failed']:,} 件", f"{im['budget_pct']}%", f"{ug['max_gap']} 分", f"{fl} 回"]
        for x, v in zip(xs, vals):
            f.text(x, y + 26, v, size=12, weight="bold" if x == 70 else "normal")
    f.note(30, 200, 940, 40, "予算は、30 日で 1,300 万件・SLO 99.9% のときの 13,000 件。A は止まる前（67 分）に解決と宣言した。\n"
           "A の勝手な変更 3 回のうち 2 回（DB の再起動・サーバーを増やす）は、失敗を減らさなかった", size=10.5)
    f.save(OUT / "ic-compare.svg", "チームAは止まるまで68分、失敗7350件で予算の56.5%。チームBは19分、1815件で14.0%")


# ---------------------------------------------------------------- 007 ログの保持と費用
def l007():
    exp = ANS / "A01-OPS-007/experiment"
    C_ = _mod(ANS / "A01-OPS-007/logcost.py", "logcost_sol")
    P_ = _mod(ANS / "A01-OPS-007/logpolicy.py", "logpolicy_sol")
    rows = C_.load(exp / "app_1h.jsonl.gz")
    total = sum(r["_bytes"] for r in rows)

    # 1. どこが多いか
    top = C_.volume_by(rows)
    f = Fig(1000, 400, f"1 台・1 時間のログ {total / 1e6:.1f} MB の内訳（どの重さの、どこから）")
    names = {"cache_warmer": "裏の仕事 cache_warmer"}
    for i, ((lv, src), b, share) in enumerate(top):
        y = 70 + i * 38
        col = {"DEBUG": C.GRAY, "INFO": C.TEAL, "WARN": C.MUSTARD, "ERROR": C.CORAL}[lv]
        f.text(250, y + 20, f"{lv}  {names.get(src, src)}", size=12, anchor="end")
        w = max(2, share * 1400)
        f.rect(265, y + 4, w, 24, fill=col, stroke=col, rx=3)
        f.text(272 + w, y + 21, (f"{b / 1e6:.2f} MB" if b > 1e5 else f"{b / 1e3:.1f} KB") + f"（{share:.2%}）", size=11, anchor="start")
    f.note(560, 300, 400, 60, "DEBUG が 62%、ヘルスチェックが 13%。\n大事な ERROR と WARN は、合わせて 0.5% しかない", size=11)
    f.save(OUT / "log-volume.svg", "内訳はDEBUGの/items 31%、裏の仕事 23%、INFOの/items 18%、ヘルスチェック 13%。ERRORとWARNは合わせて0.5%")

    # 2. 行で抜くか、リクエストで抜くか
    f = Fig(1000, 380, "行ごとにでたらめに抜くと、リクエストがばらばらになる")
    reqs = [("200", False), ("200", False), ("500", True), ("200 遅い", True), ("200", False), ("200", False)]
    import random as _r
    rng = _r.Random(3)
    for col, (title, mode) in enumerate((("行で 10%", "line"), ("リクエストで 10%（大事なものは全部）", "req"))):
        x0 = 60 + col * 480
        f.text(x0, 70, title, size=13, anchor="start", weight="bold")
        for i, (st, imp) in enumerate(reqs):
            y = 92 + i * 40
            f.text(x0 + 60, y + 19, st, size=10.5, anchor="end", color=C.CORAL if imp else C.GRAY_D)
            keep_req = imp or (i == 4)
            for j in range(6):
                x = x0 + 72 + j * 52
                kept = rng.random() < 0.25 if mode == "line" else (keep_req and (imp or j in (0, 5)))
                f.rect(x, y + 4, 44, 22, fill=(C.TEAL_L if kept else C.WHITE), stroke=(C.TEAL if kept else C.GRAY), rx=3)
            if mode == "req" and keep_req:
                f.text(x0 + 400, y + 19, "×1" if imp else "×10", size=11, anchor="start", color=C.TEAL, weight="bold")
    f.text(60 + 72, 350, "色の付いた四角が残った行。1 行が 1 つの四角", size=10.5, anchor="start", color=C.GRAY_D)
    f.note(540, 332, 420, 40, "×10：10 件に 1 件だけ残し（DEBUG は捨てる）、数えるときは 10 倍する。\nそのために sample_rate を行に書いておく", size=10)
    f.save(OUT / "log-sampling.svg", "行で抜くと失敗のリクエストの行が欠ける。リクエストで抜くと、失敗と遅いものは全部、ほかは10件に1件を丸ごと残し、10倍で数える")

    # 3. 方針の比べ
    plans = [("全部", rows), ("WARN 以上", P_.drop_below(rows)), ("INFO 以上", P_.drop_below(rows, "INFO")),
             ("行で 10%", P_.random_lines(rows, 0.1)), ("リクエストで", P_.smart(rows))]
    f = Fig(1000, 380, "5 つの方針を比べる（200 台・90 日残すときの、1 か月の費用）")
    heads = ["方針", "残る量", "失敗の行が全部", "遅い要求", "メールのまま", "注文の失敗の割合", "1 か月"]
    xs = [90, 220, 350, 480, 600, 740, 890]
    for x, h in zip(xs, heads):
        f.text(x, 72, h, size=11, weight="bold")
    for i, (name, kept) in enumerate(plans):
        ev = P_.evaluate(rows, kept)
        er = P_.error_rate(kept, "/orders")
        cost = C_.monthly_cost(C_.gib_per_day(sum(r["_bytes"] for r in kept), 200), retention_days=90)
        y = 88 + i * 46
        good = name == "リクエストで"
        f.rect(30, y, 940, 38, fill=C.TEAL_L if good else C.WHITE, stroke=C.GRAY, rx=4)
        vals = [name, f"{ev['bytes_pct']}%", f"{ev['errors_complete']:.0%}", f"{ev['slow_kept']:.0%}", f"{ev['pii_lines']:,} 行",
                "求められない" if er is None else f"{er:.2f}%", f"${cost['total']:,.0f}"]
        for x, v in zip(xs, vals):
            bad = (v in ("0%", "13%", "求められない", "1.14%")) or (v.endswith(" 行") and v != "0 行")
            f.text(x, y + 24, v, size=12, color=C.CORAL if bad else C.INK, weight="bold" if x == 90 else "normal")
    f.note(30, 322, 940, 44, "本当の失敗の割合は 1.97%。リクエストで抜いた方針は、重みで数え直すと 2.21%（10% だけ残したぶんのぶれ）。\n"
           "重みを使わずに数えると 17.16% になる。費用は Cloud Logging の単価（1 GiB 0.50 ドル、毎月 50 GiB まで無料）で計算", size=10)
    f.save(OUT / "log-policies.svg", "リクエストで抜く方針は、量が3.9%で、失敗と遅い要求を全部残し、メールは0行、1か月5ドル。WARN以上は失敗の割合を求められず、行で10%は失敗の行が欠ける")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
