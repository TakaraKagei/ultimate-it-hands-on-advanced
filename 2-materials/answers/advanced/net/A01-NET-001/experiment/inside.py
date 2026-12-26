"""コンテナの中で動かす実験（exp_packets.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import csv
import json
import os
import shutil
import subprocess
import sys

WS = "/repo/1-workspace/03-net/01-packets"
sys.path.insert(0, "/repo/2-materials/answers/advanced/net/A01-NET-001")
import pcapread as R  # noqa: E402
import tcpflow as F  # noqa: E402


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def run(loss):
    work = f"/tmp/run{loss}"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(WS, work, ignore=shutil.ignore_patterns("out"))
    subprocess.run(["sh", "tools/capture.sh", str(loss)], cwd=work, check=True, capture_output=True)
    rows = list(csv.DictReader(open(f"{work}/out/client.csv")))
    total = [float(r["total_ms"]) for r in rows]
    pk = R.read_pcap(f"{work}/out/capture.pcap")
    conns = F.analyze(pk, 8080)
    srv = [float(l.split()[2].rstrip("ms")) for l in open(f"{work}/out/server.log")]
    ping_avg = 20.0
    slow = subprocess.run([sys.executable, "review/slow_check.py"], cwd=work, capture_output=True, text=True).stdout
    out = {
        "loss": loss, "n": len(total), "mean": sum(total) / len(total),
        "p50": pct(total, 0.5), "p95": pct(total, 0.95), "p99": pct(total, 0.99), "max": max(total),
        "server_mean": sum(srv) / len(srv), "server_max": max(srv),
        "summary": F.summary(conns), "packets": len(pk), "slow_check": slow.strip(),
        "points": [{"total": t, "gap": c["max_gap_ms"], "syn": c["syn"], "retrans": c["retrans"]} for t, c in zip(total, conns)],
    }
    if loss == 3:
        # 1つの接続の、パケットの並びを取り出す（図のため）
        groups = F.group(pk)
        def pick(cond):
            for c in conns:
                if cond(c):
                    key = next(k for k, v in groups.items() if v[0]["ts"] == c["start"])  # 始まった時刻で探す
                    t0 = groups[key][0]["ts"]
                    return [{"t": (p["ts"] - t0) * 1000, "dir": "up" if p["dport"] == 8080 else "down",
                             "flags": p["flags"], "seq": p["seq"], "ack": p["ack"], "len": p["length"]} for p in groups[key]]
        out["timeline"] = {
            "normal": pick(lambda c: c["syn"] == 1 and c["retrans"] == 0 and c["max_gap_ms"] < 30),
            "syn": pick(lambda c: c["syn"] > 1),
            "fast": pick(lambda c: c["retrans"] > 0 and c["dup_acks"] >= 1 and c["max_gap_ms"] < 80),
            "tail": pick(lambda c: c["syn"] == 1 and c["retrans"] == 0 and c["max_gap_ms"] >= 150),
        }
    return out


def main():
    print(json.dumps({"runs": [run(l) for l in (0, 1, 3, 5)]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
