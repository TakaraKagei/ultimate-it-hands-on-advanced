"""09-03 の実験：小さなサイトに、お客さん・ポートを調べる人・パスワードを試し続ける人・SQL を混ぜる人の通信を流し、
サーバーの側で本物のパケットを記録する（tcpdump）。記録を fixtures/packets.json と fixtures/http_log.json に書く。

    python 09-cloud/03-layers/tools/fw_lab.py

使うのは手元の uitho-lab イメージだけ。ポートは開けない。名前は uitho-fw- で始まり、最後に必ず消す。
IP アドレスは、AWS の VPC の中と外に見えるように、文書用のアドレスに置きかえて書く。
"""

import json
import re
import subprocess
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
NET, SUB = "uitho-fw-net", "172.30.98"
IMG = "uitho-lab"
ROLE = {"10": ("10.0.1.10", "server"), "20": ("198.51.100.20", "customer"), "21": ("198.51.100.21", "customer"),
        "66": ("203.0.113.66", "scanner"), "99": ("192.0.2.99", "bruteforce"), "77": ("203.0.113.77", "sqli")}

CUSTOMER = r'''
import time, urllib.request
for i in range(15):
    urllib.request.urlopen("http://SRV/menu" if i % 2 else "http://SRV/", timeout=3).read(); time.sleep(0.3)
'''
SCANNER = r'''
import socket
for p in range(1, 121):
    s = socket.socket(); s.settimeout(0.3)
    try: s.connect(("SRV", p))
    except Exception: pass
    s.close()
'''
BRUTE = r'''
import time, urllib.request, urllib.error
for i in range(150):
    req = urllib.request.Request("http://SRV/login", data=f"user=admin&pass=guess{i}".encode(), method="POST",
                                 headers={"User-Agent": "python-requests/2.32"})
    try: urllib.request.urlopen(req, timeout=3)
    except urllib.error.HTTPError: pass
    time.sleep(0.05)
'''
SQLI = r'''
import urllib.request, urllib.error
for q in ["id=1", "id=1%27%20OR%20%271%27%3D%271", "id=1%20UNION%20SELECT%20password%20FROM%20users", "id=2",
          "q=%3Cscript%3Ealert(1)%3C%2Fscript%3E"]:
    try: urllib.request.urlopen("http://SRV/menu?" + q, timeout=3).read()
    except urllib.error.HTTPError: pass
'''


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-400:])
    return r.stdout


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-fw-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


def client(last, code, extra=""):
    code = code.replace("SRV", f"{SUB}.10")
    return subprocess.Popen(["docker", "run", "--rm", "--name", f"uitho-fw-c{last}", "--network", NET, "--ip", f"{SUB}.{last}",
                             IMG, "sh", "-c", f"{extra}python3 -c '{code}'"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


ADDR = re.compile(r"(\d+\.\d+\.\d+\.\d+)(?:\.(\d+))? > (\d+\.\d+\.\d+\.\d+)(?:\.(\d+))?:")


def parse(text):
    """tcpdump -nn -tt -v の出力 → パケットの辞書のリスト。"""
    out, head = [], None
    for line in text.splitlines():
        m = re.match(r"(\d+\.\d+) IP \(.*proto (\w+) \((\d+)\).*length (\d+)\)", line)
        if m:
            head = m
            continue
        a = ADDR.search(line)
        if head and a:
            flags = re.search(r"Flags \[([^\]]*)\]", line)
            out.append({"t": round(float(head.group(1)), 3), "proto": int(head.group(3)), "bytes": int(head.group(4)),
                        "src": a.group(1), "sport": int(a.group(2) or 0), "dst": a.group(3), "dport": int(a.group(4) or 0),
                        "flags": flags.group(1) if flags else ""})
            head = None
    return out


def remap(ip):
    last = ip.rsplit(".", 1)[1]
    return ROLE[last][0] if ip.startswith(SUB) and last in ROLE else ip


def main():
    cleanup()
    logdir = L / "out" / "log"
    logdir.mkdir(parents=True, exist_ok=True)
    for f in logdir.iterdir():
        f.unlink()
    try:
        sh("docker", "network", "create", "--subnet", f"{SUB}.0/24", NET)
        sh("docker", "run", "-d", "--name", "uitho-fw-srv", "--network", NET, "--ip", f"{SUB}.10",
           "--cap-add", "NET_ADMIN", "--cap-add", "NET_RAW", "-v", f"{L / 'app'}:/app:ro", "-v", f"{logdir}:/log", IMG,
           "sh", "-c", "tcpdump -i eth0 -nn -U -w /log/cap.pcap ip 2>/dev/null & exec python3 /app/server.py")
        time.sleep(2)
        procs = [client(20, CUSTOMER, f"ping -c 3 {SUB}.10 >/dev/null; "), client(21, CUSTOMER), client(66, SCANNER),
                 client(99, BRUTE), client(77, SQLI)]
        for p in procs:
            p.wait()
        time.sleep(1)
        sh("docker", "exec", "uitho-fw-srv", "pkill", "tcpdump", check=False)
        time.sleep(1)
        text = sh("docker", "exec", "uitho-fw-srv", "tcpdump", "-nn", "-tt", "-v", "-r", "/log/cap.pcap")
    finally:
        cleanup()
    pk = parse(text)
    for p in pk:
        p["src"], p["dst"] = remap(p["src"]), remap(p["dst"])
    pk = [p for p in pk if "172.30" not in p["src"] + p["dst"]]
    http = [json.loads(x) for x in (logdir / "http.jsonl").read_text().splitlines()]
    for h in http:
        h["ip"] = remap(h["ip"])
    (L / "fixtures" / "packets.json").write_text(json.dumps(pk, separators=(",", ":")) + "\n")
    (L / "fixtures" / "http_log.json").write_text(json.dumps(http, ensure_ascii=False, indent=0) + "\n")
    by = {}
    for p in pk:
        by[p["src"]] = by.get(p["src"], 0) + 1
    print(f"パケット {len(pk)} 個・HTTP の要求 {len(http)} 件")
    for ip, n in sorted(by.items(), key=lambda x: -x[1]):
        print(f"  {ip:15s} {n} 個")


if __name__ == "__main__":
    main()
