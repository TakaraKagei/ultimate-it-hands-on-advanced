"""レジのログとサーバーのログを突き合わせる（A01-NET-008-H1 の模範解答）。"""

import json
import re

POS = re.compile(r"^(?P<ts>\S+) (?P<store>\S+) req=(?P<req>\S+) GET (?P<path>\S+) result=(?P<result>\w+)(?P<rest>.*)$")


def parse_pos(line):
    """レジのログの1行を辞書に。読めない行は None。"""
    m = POS.match(line.strip())
    if not m:
        return None
    d = m.groupdict()
    rest = dict(kv.split("=", 1) for kv in d.pop("rest").split() if "=" in kv)
    size = re.search(r"size=(\d+)", d["path"])
    out = {"ts": d["ts"], "store": d["store"], "req": d["req"], "size": int(size.group(1)) if size else None,
           "result": d["result"], "status": int(rest["status"]) if "status" in rest else None,
           "bytes": int(rest["bytes"]) if "bytes" in rest else None,
           "ms": float(rest["ms"]) if "ms" in rest else None,
           "after": float(rest["after"].rstrip("s")) if "after" in rest else None}
    return out


def parse_server(line):
    try:
        return json.loads(line)
    except ValueError:
        return None


def load(lines, parser):
    return [r for r in (parser(x) for x in lines if x.strip()) if r is not None]


def join(pos, server):
    """リクエスト番号で突き合わせる。サーバーに記録がないものは server_status が None。"""
    srv = {r["req"]: r for r in server}
    out = []
    for p in pos:
        s = srv.get(p["req"])
        out.append({"req": p["req"], "store": p["store"], "size": p["size"], "client": p["result"],
                    "server_status": s["status"] if s else None, "server_ms": s["ms"] if s else None})
    return out


def silent_failures(joined):
    """サーバーは 2xx を返したと記録したのに、レジは受け取れなかった（ok 以外）もの。"""
    return [j for j in joined if j["client"] != "ok" and j["server_status"] is not None and 200 <= j["server_status"] < 300]


def by_store_size(joined):
    """{店: {大きさ: [成功の数, 失敗の数]}}。"""
    out = {}
    for j in joined:
        cell = out.setdefault(j["store"], {}).setdefault(j["size"], [0, 0])
        cell[0 if j["client"] == "ok" else 1] += 1
    return out


def threshold(joined, store):
    """その店で、いつも成功した最大の大きさと、一度でも失敗した最小の大きさ。どちらもなければ None。"""
    rows = [j for j in joined if j["store"] == store]
    failed = [j["size"] for j in rows if j["client"] != "ok"]
    min_fail = min(failed) if failed else None
    ok_sizes = {j["size"] for j in rows} - set(failed)
    ok_below = [s for s in ok_sizes if min_fail is None or s < min_fail]
    return {"max_ok": max(ok_below) if ok_below else None, "min_fail": min_fail}
