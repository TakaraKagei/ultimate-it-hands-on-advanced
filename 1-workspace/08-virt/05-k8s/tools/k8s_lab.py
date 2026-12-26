"""08-05 の実験：手元の kind のクラスターで、HPA・設定の反映・Secret・Helm のロールバックを測る。

    python 08-virt/05-k8s/tools/k8s_lab.py            # 全部（20 分くらい）
    python 08-virt/05-k8s/tools/k8s_lab.py hpa        # 1 つだけ（hpa・norequests・config・secret・rollback・render）

前提：kind・kubectl・helm、クラスター uitho-k8s（kind create cluster --name uitho-k8s）、
metrics-server（--kubelet-insecure-tls 付き。テストのためだけの設定）、イメージ uitho-k8s-app:1（kind load 済み）。
結果は fixtures/k8s_measured.json に足していく。クラスターの外には何も作らない。
"""

import base64
import json
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
CHART = L / "chart" / "komorebi"
YAMADA = L / "review" / "values-yamada.yaml"
OUT = L / "fixtures" / "k8s_measured.json"
CTX = ["--context", "kind-uitho-k8s"]
REL = "web"


def sh(*cmd, check=True, inp=None):
    r = subprocess.run(cmd, capture_output=True, text=True, input=inp)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr[-600:]}")
    return r.stdout


def k(*a, check=True, inp=None):
    return sh("kubectl", *CTX, *a, check=check, inp=inp)


def helm(*a, check=True):
    return sh("helm", "--kube-context", "kind-uitho-k8s", *a, check=check)


def save(key, value):
    d = json.loads(OUT.read_text()) if OUT.exists() else {}
    d[key] = value
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def fresh(*extra):
    helm("uninstall", REL, "--wait", check=False)
    k("delete", "job", "load", "--ignore-not-found", "--wait=true")
    k("create", "secret", "generic", "komorebi-db", "--from-literal=password=uitho-fake-db-password-not-real",
      "--dry-run=client", "-o", "yaml")
    k("apply", "-f", "-", inp=k("create", "secret", "generic", "komorebi-db",
                                "--from-literal=password=uitho-fake-db-password-not-real", "--dry-run=client", "-o", "yaml"))
    helm("install", REL, str(CHART), "--wait", "--timeout", "120s", *extra)


PLAN = "12:180,4:150,0:150"      # 1 秒あたり 12 → 4 → 0（各段階の秒）


def start_load(plan=PLAN, ms=20):
    k("delete", "job", "load", "--ignore-not-found", "--wait=true")
    job = {"apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": "load"},
           "spec": {"backoffLimit": 0, "template": {"spec": {"restartPolicy": "Never", "containers": [{
               "name": "load", "image": "uitho-k8s-app:1", "imagePullPolicy": "IfNotPresent",
               "command": ["python", "/app/load.py", f"http://{REL}/work?ms={ms}", plan]}]}}}}
    k("apply", "-f", "-", inp=json.dumps(job))


def hpa_row(t0):
    h = json.loads(k("get", "hpa", REL, "-o", "json"))
    st = h.get("status", {})
    cpu = None
    for m in st.get("currentMetrics", []) or []:
        cpu = m.get("resource", {}).get("current", {}).get("averageUtilization")
    conds = {c["type"]: (c["status"], c.get("reason")) for c in st.get("conditions", [])}
    ready = json.loads(k("get", "deploy", REL, "-o", "json"))["status"].get("readyReplicas", 0)
    return {"t": round(time.time() - t0), "cpu": cpu, "current": st.get("currentReplicas"),
            "desired": st.get("desiredReplicas"), "ready": ready, "conditions": conds}


def run_hpa():
    fresh()
    time.sleep(45)
    t0 = time.time()
    start_load()
    total = sum(float(x.split(":")[1]) for x in PLAN.split(","))
    rows = []
    while time.time() - t0 < total + 30:
        rows.append(hpa_row(t0))
        time.sleep(15)
    save("hpa", {"plan": PLAN, "work_ms": 20, "request_cpu_m": 100, "target": 50,
                 "min": 2, "max": 8, "scale_down_window": 60, "rows": rows})
    print("hpa", [(r["t"], r["cpu"], r["current"]) for r in rows])


def run_norequests():
    fresh("--set", "resources=null")      # null でキーを消す（{} だと既定の値と混ざって消えない）
    t0 = time.time()
    start_load("12:120")
    rows = []
    while time.time() - t0 < 120:
        time.sleep(20)
        rows.append(hpa_row(t0))
    h = json.loads(k("get", "hpa", REL, "-o", "json"))
    msgs = {c["type"]: c.get("message", "") for c in h["status"].get("conditions", [])}
    save("norequests", {"rows": rows, "messages": msgs})
    print("norequests", rows[-1], msgs.get("ScalingActive", "")[:120])


def pod_config(pod):
    out = k("exec", pod, "--", "python", "-c",
            "import urllib.request;print(urllib.request.urlopen('http://localhost:8080/config').read().decode())")
    return json.loads(out)


def pods():
    d = json.loads(k("get", "pods", "-l", f"app={REL}", "-o", "json"))
    return sorted(p["metadata"]["name"] for p in d["items"]
                  if p["status"].get("phase") == "Running" and not p["metadata"].get("deletionTimestamp"))


def run_config():
    res = {}
    for mode, roll in (("no_checksum", "false"), ("checksum", "true")):
        fresh("--set", "hpa.enabled=false", "--set", "replicas=2", "--set", f"rolloutOnConfigChange={roll}")
        before = pods()
        t0 = time.time()
        helm("upgrade", REL, str(CHART), "--set", "hpa.enabled=false", "--set", "replicas=2",
             "--set", f"rolloutOnConfigChange={roll}", "--set", "greeting=本日のおすすめはブレンドです")
        rows = []
        while time.time() - t0 < 150:
            now = pods()
            vals = []
            for p in now:
                try:
                    c = pod_config(p)
                    vals.append({"pod": p, "env": c["env"], "file": c["file"]})
                except RuntimeError:
                    pass
            rows.append({"t": round(time.time() - t0, 1), "pods": vals, "same_pods": now == before})
            if vals and all(v["file"] != "いらっしゃいませ" and v["env"] != "いらっしゃいませ" for v in vals):
                break
            time.sleep(3)
        res[mode] = rows
        print(mode, [(r["t"], [(v["env"][:4], (v["file"] or "")[:4]) for v in r["pods"]]) for r in rows][-3:])
    save("config", res)


def run_secret():
    fresh()
    s = json.loads(k("get", "secret", "komorebi-db", "-o", "json"))
    raw = s["data"]["password"]
    save("secret", {"stored": raw, "decoded": base64.b64decode(raw).decode(), "type": s["type"]})


def run_rollback():
    fresh()
    helm("upgrade", REL, str(CHART), "--set", "version=2", "--wait", "--timeout", "120s")
    r = subprocess.run(["helm", "--kube-context", "kind-uitho-k8s", "upgrade", REL, str(CHART), "--set", "image=uitho-k8s-app:missing",
                        "--wait", "--timeout", "45s"], capture_output=True, text=True)
    bad_pods = json.loads(k("get", "pods", "-l", f"app={REL}", "-o", "json"))["items"]
    reasons = sorted({cs.get("state", {}).get("waiting", {}).get("reason") for p in bad_pods
                      for cs in p["status"].get("containerStatuses", []) if cs.get("state", {}).get("waiting")})
    ready_during = json.loads(k("get", "deploy", REL, "-o", "json"))["status"].get("readyReplicas", 0)
    t0 = time.time()
    helm("rollback", REL, "2", "--wait", "--timeout", "120s")
    took = round(time.time() - t0, 1)
    hist = json.loads(helm("history", REL, "-o", "json"))
    save("rollback", {"upgrade_exit": r.returncode, "upgrade_error": r.stderr.strip()[-200:], "waiting_reasons": reasons,
                      "ready_during_bad": ready_during, "rollback_sec": took,
                      "history": [{"revision": h["revision"], "status": h["status"], "description": h["description"]} for h in hist]})
    print("rollback", r.returncode, reasons, ready_during, took)


def run_render():
    fx = L / "fixtures"
    (fx / "rendered_fixed.yaml").write_text(helm("template", REL, str(CHART)))
    (fx / "rendered_yamada.yaml").write_text(helm("template", REL, str(CHART), "-f", str(YAMADA)))


def gw_addr():
    for _ in range(60):
        g = json.loads(k("get", "gateway", f"{REL}-gw", "-o", "json"))
        addrs = g.get("status", {}).get("addresses") or []
        if addrs:
            return addrs[0]["value"]
        time.sleep(2)
    raise RuntimeError("Gateway にアドレスが付かない（cloud-provider-kind が動いているか）")


def inside_kind(script):
    """kind のネットワークの中のコンテナから、Python で試す（macOS では、手元から LB の IP に届かないため）。"""
    return sh("docker", "run", "--rm", "--network", "kind", "uitho-lab", "python3", "-c", script)


def run_gateway():
    fresh("--set", "hpa.enabled=false", "--set", "replicas=2", "--set", "gateway.enabled=true")
    helm("install", "web2", str(CHART), "--wait", "--timeout", "120s", "--set", "hpa.enabled=false", "--set", "replicas=1",
         "--set", "version=2", "--set", "rolloutOnConfigChange=false")
    addr = gw_addr()
    count = """
import json, urllib.request, collections, time
c = collections.Counter(); err = 0
for i in range(400):
    try:
        c[json.loads(urllib.request.urlopen('http://{a}/config', timeout=5).read())['version']] += 1
    except Exception:
        err += 1; time.sleep(0.2)
print(json.dumps({{'versions': c, 'errors': err}}))
"""
    res = {"address_kind": "LoadBalancer の IP（kind のネットワークの中だけで届く）"}
    res["all_v1"] = json.loads(inside_kind(count.format(a=addr)))
    helm("upgrade", REL, str(CHART), "--set", "hpa.enabled=false", "--set", "replicas=2", "--set", "gateway.enabled=true",
         "--set", "gateway.weight=90", "--set", "gateway.canary.service=web2", "--set", "gateway.canary.weight=10")
    time.sleep(8)
    res["canary_90_10"] = json.loads(inside_kind(count.format(a=addr)))
    helm("uninstall", "web2", "--wait", check=False)
    route = json.loads(k("get", "httproute", REL, "-o", "json"))
    res["route_status"] = [{"type": c["type"], "status": c["status"], "reason": c.get("reason")}
                           for p in route.get("status", {}).get("parents", []) for c in p.get("conditions", [])]
    save("gateway", res)
    print("gateway", res)


STEPS = {"gateway": run_gateway, "render": run_render, "secret": run_secret, "rollback": run_rollback, "config": run_config,
         "norequests": run_norequests, "hpa": run_hpa}

if __name__ == "__main__":
    names = sys.argv[1:] or list(STEPS)
    for n in names:
        STEPS[n]()
    helm("uninstall", REL, "--wait", check=False)
    k("delete", "job", "load", "--ignore-not-found")
