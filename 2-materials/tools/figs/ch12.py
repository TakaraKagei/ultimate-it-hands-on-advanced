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


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
