"""ページの読み込みの、かんたんなモデル（A01-WEB-001-H2 の模範解答）。"""


def simulate(html_ms, tags):
    """tags：文書の順の辞書のリスト。kind は css・script・img・text。
    ms（取ってくる時間）・mode（script：blocking・defer・async）・exec（script の実行の時間）・
    preload（img・css：html_ms から取り始める）・lcp（いちばん大きい要素なら True）。"""
    t = html_ms
    items, css_done, defers = [], [], []
    renders, lcp = [], None
    for i, g in enumerate(tags):
        kind = g["kind"]
        start = html_ms if g.get("preload") else t
        end = start + g.get("ms", 0)
        if kind == "css":
            css_done.append(end)
            items.append({"i": i, "kind": kind, "start": start, "end": end})
        elif kind == "script":
            mode = g.get("mode", "blocking")
            item = {"i": i, "kind": kind, "mode": mode, "start": start, "end": end}
            if mode == "blocking":
                run = max([end] + css_done)
                t = run + g.get("exec", 0)
                item["ran"] = (run, t)
            elif mode == "defer":
                defers.append(item)
            else:
                item["ran"] = (end, end + g.get("exec", 0))
            items.append(item)
        else:
            ready = max([t] + css_done)
            if kind == "img":
                ready = max(ready, end)
                items.append({"i": i, "kind": kind, "start": start, "end": end})
            renders.append(ready)
            if g.get("lcp"):
                lcp = ready
    parse_end = t
    dcl = parse_end
    for item in defers:
        run = max([dcl, item["end"]] + css_done)
        dcl = run + tags[item["i"]].get("exec", 0)
        item["ran"] = (run, dcl)
    return {"fcp": min(renders) if renders else None, "lcp": lcp, "parse_end": parse_end, "dcl": dcl,
            "items": items}


def lcp_parts(result, html_ms, tags):
    """LCP を4つに分ける：TTFB・読み込みまでの待ち・読み込み・描画までの待ち。"""
    idx = next(i for i, g in enumerate(tags) if g.get("lcp"))
    res = next((x for x in result["items"] if x["i"] == idx), None)
    if res is None:
        return {"ttfb": html_ms, "load_delay": 0, "load_duration": 0, "render_delay": result["lcp"] - html_ms}
    return {"ttfb": html_ms, "load_delay": res["start"] - html_ms, "load_duration": res["end"] - res["start"],
            "render_delay": result["lcp"] - res["end"]}
