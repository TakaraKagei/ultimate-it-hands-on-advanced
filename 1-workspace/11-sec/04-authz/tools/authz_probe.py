"""11-04 の実験：だれが・何に・何をできるかを、全部の組み合わせで試す（2つの版を手元で動かす）。

    python 11-sec/04-authz/tools/authz_probe.py

6 人 × 5 つの操作 × 対象（店 3・注文 4・従業員 3）を、127.0.0.1 の空いているポートで動かした API に送る。
結果は fixtures/matrix.json。あわせて、直した版を 30 日使ったことにした記録 fixtures/access_log.jsonl を作る。
"""

import json
import random
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L / "app"))
from data import EMPLOYEES, ORDERS, STORES, USERS  # noqa: E402

ACTIONS = {"sales:read": ("GET", "/stores/{}/sales", STORES), "order:read": ("GET", "/orders/{}", ORDERS),
           "order:refund": ("POST", "/orders/{}/refund", ORDERS),
           "employee:read_salary": ("GET", "/employees/{}/salary", EMPLOYEES),
           "menu:update": ("PUT", "/stores/{}/menu", STORES)}
TRICKS = [("sato", "order:read", "o2", {"X-Store": "s2"}), ("sato", "employee:read_salary", "e1", {}),
          ("tanaka", "order:read", "o1", {}), ("audit", "menu:update", "s1", {})]


def call(port, token, method, path, extra=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=b"{}" if method != "GET" else None,
                                 headers={"Authorization": f"Bearer {token}", **(extra or {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def run(app):
    p = subprocess.Popen([sys.executable, str(L / "app" / app), "0"], stdout=subprocess.PIPE, text=True, cwd=L / "app")
    port = int(p.stdout.readline().split()[1])
    rows, tricks = [], []
    try:
        for token, u in USERS.items():
            for action, (method, path, table) in ACTIONS.items():
                for rid in table:
                    code, body = call(port, token, method, path.format(rid))
                    rows.append({"user": u["id"], "role": u["role"], "action": action, "resource": rid,
                                 "status": code, "why": body.get("why")})
        tok = {u["id"]: t for t, u in USERS.items()}
        for user, action, rid, extra in TRICKS:
            method, path, _ = ACTIONS[action]
            code, body = call(port, tok[user], method, path.format(rid), extra)
            tricks.append({"user": user, "action": action, "resource": rid, "headers": extra, "status": code, "why": body.get("why")})
    finally:
        p.terminate()
        p.wait()
    return rows, tricks


def make_log(fixed_rows, days=30, seed=11):
    """直した版で許された操作のうち、ふだん使うものだけを、30 日ぶん使ったことにする。"""
    rng = random.Random(seed)
    usual = {"staff": ["order:read"], "manager": ["sales:read", "order:read", "order:refund", "menu:update", "employee:read_salary"],
             "area_manager": ["sales:read"], "auditor": ["sales:read"], "hq_admin": ["sales:read", "order:refund", "menu:update"]}
    ok = [r for r in fixed_rows if r["status"] == 200]
    log = []
    for day in range(1, days + 1):
        for r in ok:
            if r["action"] in usual[r["role"]] and rng.random() < 0.3:
                log.append({"day": day, "user": r["user"], "role": r["role"], "action": r["action"], "resource": r["resource"]})
    return log


if __name__ == "__main__":
    out = {}
    for name, app in [("original", "store_api.py"), ("fixed", "store_api_fixed.py")]:
        rows, tricks = run(app)
        out[name] = {"rows": rows, "tricks": tricks}
        print(name, "許された", sum(r["status"] == 200 for r in rows), "/", len(rows))
        for t in tricks:
            print("  ", t["user"], t["action"], t["resource"], t["headers"] or "", t["status"], t["why"])
    (L / "fixtures" / "matrix.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    log = make_log(out["fixed"]["rows"])
    (L / "fixtures" / "access_log.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in log), encoding="utf-8")
    print("記録", len(log), "行")
