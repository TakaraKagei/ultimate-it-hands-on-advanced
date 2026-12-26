"""09-03 の分析：記録したパケットに、自分の layers.py（SG と ACL）と detect.py（フローログの分析・WAF）を当てる。

    python 09-cloud/03-layers/tools/layers_lab.py

out/flow_<ACL の名前>.log に、フローログの既定の形式の行を書く。
"""

import json
import sys
from collections import Counter
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import detect  # noqa: E402
import layers  # noqa: E402


def main():
    fx = L / "fixtures"
    pk = json.loads((fx / "packets.json").read_text())
    rules = json.loads((fx / "rules.json").read_text())
    http = json.loads((fx / "http_log.json").read_text())
    (L / "out").mkdir(exist_ok=True)
    res = {"packets": len(pk), "requests": len(http), "acl": {}, "waf": {}}
    for name in ["nacl_yamada", "nacl_fixed"]:
        acts = layers.run(pk, rules["sg_web"], rules[name], rules["local"])
        lines = layers.flow_records(pk, acts)
        (L / "out" / f"flow_{name}.log").write_text("\n".join(lines) + "\n")
        recs = [detect.parse(x) for x in lines]
        rej = Counter(p["src"] for p, a in zip(pk, acts) if a == "REJECT")
        res["acl"][name] = {"actions": dict(Counter(a or "none" for a in acts)), "summary": detect.summary(recs),
                            "scans": detect.port_scans(recs), "reject_by_src": dict(rej),
                            "icmp": [x for x in lines if x.split()[7] == "1"]}
        print(f"\n[{name}] パケット：{dict(Counter(a or '送られない' for a in acts))}")
        print(f"  フローログ {len(lines)} 行。拒否の送り元：{dict(rej)}")
        print(f"  ポートを調べているように見える送り元：{detect.port_scans(recs)}")
    for name in ["waf", "waf_yamada"]:
        out = detect.waf(http, rules[name])
        reqs = sorted(http, key=lambda q: q["t"])
        c = Counter((q["ip"], r["action"], r["rule"] or "既定") for q, r in zip(reqs, out))
        cnt = Counter(n for r in out for n in r["counted"])
        res["waf"][name] = {"by": [[*k, v] for k, v in sorted(c.items())], "counted": dict(cnt)}
        print(f"\n[{name}]")
        for (ip, act, rule), n in sorted(c.items()):
            print(f"  {ip:15s} {act:5s} {rule:10s} {n}")
        print(f"  Count：{dict(cnt)}")
    (L / "out" / "layers.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
