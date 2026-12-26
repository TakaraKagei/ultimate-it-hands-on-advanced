"""練習用のインターネットで、あなたの bgpsim.py を動かす。

    python3 tools/simrun.py topology.json                         # ふつう：各 AS からお店への道
    python3 tools/simrun.py topology.json --fail 64499,64510      # お店と ISP-A の線を切る
    python3 tools/simrun.py topology.json --hijack 64511 2001:db8:4b00::/48   # あやしい AS が同じ接頭辞を出す
    python3 tools/simrun.py topology.json --hijack 64511 2001:db8:4b00::/49,2001:db8:4b00:8000::/49
    python3 tools/simrun.py topology.json --policy review/shop_router.json    # お店のルーターの設定を使う
    （どれにも --json を付けると、結果を JSON で出す）

お店以外の AS も、それぞれ自分の接頭辞（2001:db8:XX00::/40）を出している。
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bgpsim as G  # noqa: E402


def build(topo):
    net = G.Net()
    for a, b, rel in topo["links"]:
        net.link(a, b, rel)
    own = {}
    for k, asn in enumerate(sorted(int(x) for x in topo["names"])):
        if asn == topo["shop"]["asn"]:
            continue
        own[asn] = f"2001:db8:{0x10 + k:x}00::/40"
        net.announce(asn, own[asn])
    net.announce(topo["shop"]["asn"], topo["shop"]["prefix"])
    return net, own


def walk(net, asn, addr):
    """実際にパケットが進む道：各 AS が、自分の表でいちばん長く一致する経路の隣へ渡す。
    届けば (道, 行き先の AS, 接頭辞)、表に経路がない・線が切れている・ぐるぐる回るなら (道, None, 理由)。"""
    path, cur, prefix = [asn], asn, None
    while True:
        hit = net.lookup(cur, addr)
        if hit is None:
            return path, None, "経路がない"
        prefix, r = hit
        if r["from"] is None:
            return path, cur, prefix
        if r["from"] not in net.rel[cur]:
            return path, None, "線が切れている"
        cur = r["from"]
        if cur in path:
            return path + [cur], None, "ぐるぐる回る"
        path.append(cur)


def table(net, topo):
    names = topo["names"]
    out = {}
    for asn in sorted(net.rel):
        path, dest, note = walk(net, asn, topo["shop"]["server"])
        out[asn] = {"path": path, "to": names[str(dest)] if dest else None, "note": note}
    return out


def through(net, asn):
    """asn を通る経路を選んでいる (AS, 接頭辞) の数（自分の経路と、自分への経路は数えない）。"""
    n = 0
    for a, rib in net.rib.items():
        for p, r in rib.items():
            if a != asn and asn in r["path"][1:-1]:
                n += 1
    return n


def main(argv):
    topo = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    opts = argv[1:]
    as_json = "--json" in opts
    net, own = build(topo)
    res = {}
    if "--policy" in opts:
        pol = json.loads(Path(opts[opts.index("--policy") + 1]).read_text(encoding="utf-8"))
        if pol.get("export") == "all":
            net.export_all.add(pol["asn"])
    res["rounds"] = net.run()
    res["before"] = table(net, topo)
    res["through_shop"] = through(net, topo["shop"]["asn"])
    if "--fail" in opts:
        a, b = (int(x) for x in opts[opts.index("--fail") + 1].split(","))
        net.unlink(a, b)
        t = table(net, topo)
        history = [{"round": 0, "changed": 0, "unreachable": sum(v["to"] is None for v in t.values()),
                    "who": [k for k, v in t.items() if v["to"] is None]}]
        for i in range(100):
            ch = net.step()
            t = table(net, topo)
            history.append({"round": i + 1, "changed": ch, "unreachable": sum(v["to"] is None for v in t.values()),
                            "who": [k for k, v in t.items() if v["to"] is None]})
            if ch == 0:
                break
        res["fail"] = {"link": [a, b], "history": history, "after": table(net, topo)}
    if "--hijack" in opts:
        i = opts.index("--hijack")
        rogue, prefixes = int(opts[i + 1]), opts[i + 2].split(",")
        for p in prefixes:
            net.announce(rogue, p)
        res["hijack"] = {"rogue": rogue, "prefixes": prefixes, "rounds": net.run(), "after": table(net, topo)}
    if as_json:
        print(json.dumps(res, ensure_ascii=False))
        return
    names = topo["names"]
    show = res.get("hijack", res.get("fail", {})).get("after", res["before"])
    print(f"落ち着くまで {res['rounds']} ラウンド。お店を通る経路：{res['through_shop']} 本")
    if "fail" in res:
        for h in res["fail"]["history"]:
            print(f"  線を切ってから {h['round']} ラウンド目：変わった {h['changed']}、お店に届かない AS {h['unreachable']} {h['who']}")
    print(f"{'AS':<14}{'お店のサーバーへの道':<40}行き先")
    for asn, v in show.items():
        name = f"{names[str(asn)]}({asn})"
        way = " → ".join(str(x) for x in v["path"])
        print(f"{name:<14}{way:<40}{v['to'] or '届かない'}（{v['note']}）")

if __name__ == "__main__":
    main(sys.argv[1:])
