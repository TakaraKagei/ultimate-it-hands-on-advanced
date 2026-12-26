"""11-06 の実験：「社内なら信じる」平らなネットワークと、ゼロトラストの形を、Docker の中で比べる。

    python 11-sec/06-zerotrust/tools/zt_lab.py      # 両方の形を作って試し、消す（2分ほど）

攻撃者は、乗っ取られた alice のノートパソコン（社内のネットワークにいる）。
すべてのコンテナは、外にポートを出さない。鍵・トークンは練習用で、out/ に作る（Git に入れない）。
"""

import base64
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT, FIX = L / "out", L / "fixtures"
IMG = "python:3.14-alpine"
NETS = {"office": "10.231.1.0/24", "seg-wiki": "10.231.2.0/24", "seg-payroll": "10.231.3.0/24", "seg-db": "10.231.4.0/24"}
TOPOLOGY = {
    "flat": {"laptop-alice": ["office"], "laptop-bob": ["office"], "wiki": ["office"], "payroll": ["office"], "db": ["office"]},
    "zt": {"laptop-alice": ["office"], "laptop-bob": ["office"], "proxy": ["office", "seg-wiki", "seg-payroll"],
           "wiki": ["seg-wiki"], "payroll": ["seg-payroll", "seg-db"], "db": ["seg-db"]},
}


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"失敗：{' '.join(cmd)}\n{r.stderr}")
    return r


def token(sub, groups, device, ttl):
    body = base64.urlsafe_b64encode(json.dumps({"sub": sub, "groups": groups, "device": device,
                                                "exp": int(time.time()) + ttl}).encode()).decode().rstrip("=")
    return body + "." + hmac.new((OUT / "state" / "idp.key").read_bytes(), body.encode(), hashlib.sha256).hexdigest()


def devices(alice_os=16):
    d = json.loads((OUT / "devices_base.json").read_text())
    d["dev-alice"]["os"] = alice_os
    (OUT / "state" / "devices.json").write_text(json.dumps(d))


def prepare():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "state").mkdir(parents=True)
    for k in ("idp", "proxy"):
        (OUT / "state" / f"{k}.key").write_bytes(os.urandom(32))
    base = {"dev-alice": {"key": os.urandom(32).hex(), "os": 16, "disk_encrypted": True},
            "dev-bob": {"key": os.urandom(32).hex(), "os": 16, "disk_encrypted": True}}
    (OUT / "devices_base.json").write_text(json.dumps(base))
    devices()
    return base


def up(mode):
    for n, cidr in NETS.items():
        sh("docker", "network", "create", "--internal", "--subnet", cidr, "--label", "project=uitho-cloud", f"uitho-zt-{n}", check=False)
    for name, nets in TOPOLOGY[mode].items():
        if name.startswith("laptop"):
            cmd = ["sleep", "3600"]
        elif name == "proxy":
            cmd = ["python", "/lab/node.py", "proxy"]
        else:
            cmd = ["python", "/lab/node.py", "service", name, mode]
        sh("docker", "create", "--name", f"uitho-zt-{name}", "--network", f"uitho-zt-{nets[0]}", "--network-alias", name,
           "--label", "project=uitho-cloud", "-e", f"TRUST_CIDR={NETS['office']}",
           "-v", f"{L / 'lab'}:/lab:ro", "-v", f"{OUT / 'state'}:/state:ro", IMG, *cmd)
        for n in nets[1:]:
            sh("docker", "network", "connect", "--alias", name, f"uitho-zt-{n}", f"uitho-zt-{name}")
        sh("docker", "start", f"uitho-zt-{name}")
    time.sleep(2)


def down():
    for name in TOPOLOGY["zt"]:
        sh("docker", "rm", "-f", f"uitho-zt-{name}", check=False)
    for n in NETS:
        sh("docker", "network", "rm", f"uitho-zt-{n}", check=False)


def probe(laptop, spec):
    r = sh("docker", "exec", f"uitho-zt-{laptop}", "python", "/lab/node.py", "probe", json.dumps(spec))
    return json.loads(r.stdout)


def short(r):
    b = r["body"]
    return {"status": r["status"], "detail": b.get("error") or b.get("why") or ""}


def run_flat():
    res = {"scan": probe("laptop-alice", {"scan": ["wiki", "payroll", "db", "proxy"]})}
    for s in ("wiki", "payroll", "db"):
        r = probe("laptop-alice", {"get": f"http://{s}:8080/"})
        res[f"{s}_no_credentials"] = short(r) | {"leaked": "data" in r["body"]}
    return res


def run_zt(base):
    a = {"device": "dev-alice", "device_key": base["dev-alice"]["key"]}
    b = {"device": "dev-bob", "device_key": base["dev-bob"]["key"]}
    ta, tb = token("alice", ["eng"], "dev-alice", 300), token("bob", ["hr"], "dev-bob", 300)
    P = "http://proxy:8080"
    res = {"scan": probe("laptop-alice", {"scan": ["wiki", "payroll", "db", "proxy"]})}
    res["wiki_no_token"] = short(probe("laptop-alice", {"get": f"{P}/wiki"}))
    res["wiki_alice"] = short(probe("laptop-alice", {"get": f"{P}/wiki", "token": ta, **a}))
    res["payroll_alice"] = short(probe("laptop-alice", {"get": f"{P}/payroll", "token": ta, **a}))
    res["payroll_stolen_bob_token"] = short(probe("laptop-alice", {"get": f"{P}/payroll", "token": tb, **a}))
    res["payroll_stolen_bob_token_own_device_name"] = short(probe("laptop-alice", {"get": f"{P}/payroll", "token": tb,
                                                                                  "device": "dev-bob", "device_key": base["dev-alice"]["key"]}))
    res["payroll_bob"] = short(probe("laptop-bob", {"get": f"{P}/payroll", "token": tb, **b}))
    res["db_bob"] = short(probe("laptop-bob", {"get": f"{P}/db", "token": tb, **b}))
    res["forged_token"] = short(probe("laptop-alice", {"get": f"{P}/payroll", "token": ta.split(".")[0].replace("A", "B", 1) + "." + ta.split(".")[1], **a}))
    tb_short = token("bob", ["hr"], "dev-bob", 8)       # 8 秒だけ使えるトークン（作ってすぐ使う）
    res["payroll_bob_short_token"] = short(probe("laptop-bob", {"get": f"{P}/payroll", "token": tb_short, **b}))
    time.sleep(9)
    res["payroll_bob_short_token_after_9s"] = short(probe("laptop-bob", {"get": f"{P}/payroll", "token": tb_short, **b}))
    devices(alice_os=13)
    res["wiki_alice_old_os"] = short(probe("laptop-alice", {"get": f"{P}/wiki", "token": ta, **a}))
    devices(alice_os=16)
    res["wiki_alice_updated"] = short(probe("laptop-alice", {"get": f"{P}/wiki", "token": ta, **a}))
    logs = [json.loads(x) for x in sh("docker", "logs", "uitho-zt-proxy").stdout.splitlines() if x.startswith("{")]
    return res, logs


if __name__ == "__main__":
    down()
    base = prepare()
    out = {}
    try:
        up("flat")
        out["flat"] = run_flat()
        down()
        up("zt")
        out["zt"], logs = run_zt(base)
    finally:
        down()
    out["topology"] = TOPOLOGY
    (FIX / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    t0 = logs[0]["time"] if logs else 0
    for x in logs:
        x["time"] = round(x["time"] - t0, 2)
    (FIX / "proxy_log.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in logs), encoding="utf-8")
    for mode in ("flat", "zt"):
        for k, v in out[mode].items():
            print(mode, k, v)
    print("消した")
