"""11-01 の実験：「ギフトを贈る」API を手元で動かし、脅威モデルで挙げた攻撃を本当に試す。

    python 11-sec/01-threat/tools/probe.py          # 穴のある版と直した版の両方
    python 11-sec/01-threat/tools/probe.py fixed    # 片方だけ（original・fixed）

API は 127.0.0.1 の空いているポートで動かし、終わったら止める。外には何も送らない。
結果は fixtures/probes.json に書く。「attack_worked」が true なら、攻撃が通った（穴がある）。
"""

import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

L = Path(__file__).resolve().parent.parent
APPS = {"original": L / "app" / "gift_api.py", "fixed": L / "app" / "gift_api_fixed.py"}
OUT = L / "fixtures" / "probes.json"
SECRET = b"lab-only-not-a-real-secret"   # 直した版の既定の鍵（教材の実験用。本物の鍵ではない）
ALICE = {"Authorization": "Bearer tok-alice"}


class Api:
    def __init__(self, version):
        self.tmp = tempfile.mkdtemp(prefix="uitho-gift-")
        self.audit = Path(self.tmp) / "audit.jsonl"
        env = {**os.environ, "AUDIT_LOG": str(self.audit)}
        self.p = subprocess.Popen([sys.executable, str(APPS[version]), "0"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, env=env, cwd=self.tmp)
        self.base = f"http://127.0.0.1:{self.p.stdout.readline().split()[1]}"

    def call(self, method, path, body=None, headers=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()
        except (urllib.error.URLError, ConnectionError) as e:
            return 0, f"送りきる前に接続を切られた（{e}）"

    def json(self, *a, **k):
        code, text = self.call(*a, **k)
        try:
            return code, json.loads(text)
        except ValueError:
            return code, text

    def pay(self, gid, signed):
        raw = json.dumps({"gift_id": gid, "status": "paid"}).encode()
        h = {"X-Signature": hmac.new(SECRET, raw, hashlib.sha256).hexdigest()} if signed else {}
        return self.call("POST", "/payments/webhook", raw=raw, headers=h)[0]

    def stop(self):
        self.p.terminate()
        self.p.wait()


def new_gift(api, amount=3000, price=None):
    code, b = api.json("POST", "/gifts", {"to_email": "friend@example.com", "amount": amount,
                                          "price": amount if price is None else price, "message": "おめでとう"}, ALICE)
    return b["id"]




def probes(version):
    api = Api(version)
    res = []

    def add(pid, threats, worked, evidence):
        res.append({"probe": pid, "threats": threats, "attack_worked": worked, "evidence": evidence})
    try:
        # 決済会社のふり：署名なしの webhook で「支払い済み」にする
        gid = new_gift(api)
        code = api.pay(gid, signed=False)
        st = api.json("GET", f"/gifts/{gid}", headers=ALICE)[1]
        add("forged_webhook", ["provider-S", "f3-T"], isinstance(st, dict) and st.get("status") == "paid",
            f"署名なしの webhook は {code}。ギフトの状態は {st.get('status') if isinstance(st, dict) else '-'}")

        # 支払う額の書きかえ：10000 円分のギフトを 100 円で
        gid = new_gift(api, amount=10000, price=100)
        st = api.json("GET", f"/gifts/{gid}", headers=ALICE)[1]
        add("price_tamper", ["f1-T"], st.get("price") == 100, f"金額 {st.get('amount')} 円のギフトで、支払う額は {st.get('price')} 円")

        # 受け取る人のふり：コードを総当たり
        gid = new_gift(api)
        api.pay(gid, signed=True if version == "fixed" else False)
        t0, tries, worked, last = time.time(), 0, False, None
        for n in range(10000):
            tries += 1
            last, _ = api.call("POST", f"/gifts/{gid}/redeem", {"code": f"{n:04d}", "name": "attacker"})
            if last == 200:
                worked = True
                break
            if last == 429:
                break
        add("guess_code", ["recipient-S", "api-D"], worked,
            f"{tries} 回目で{'受け取れた' if worked else f'止まった（{last}）'}。{time.time() - t0:.2f} 秒")

        # 順番の ID で、ほかの人のギフトを見る
        found = []
        for i in range(1, 11):
            code, b = api.json("GET", f"/gifts/{i}")
            if code == 200 and isinstance(b, dict) and b.get("sender") != "alice":
                found.append(b["to_email"])
        add("enumerate_ids", ["api-I", "f5-I"], bool(found), f"ログインなしで、ほかの人のギフト {len(found)} 件の宛先が見えた")

        # 壊れた JSON で、失敗の中身を見る
        code, text = api.call("POST", "/gifts", raw=b"{broken", headers=ALICE)
        add("error_detail", ["api-I"], "Traceback" in text,
            f"{code}：" + ("内部のファイルの場所と行が返った" if "Traceback" in text else "中身のない失敗のメッセージ"))

        # 大きすぎる本文
        big = json.dumps({"to_email": "x@example.com", "amount": 3000, "price": 3000, "message": "あ" * 700_000}).encode()
        code, _ = api.call("POST", "/gifts", raw=big, headers=ALICE)
        add("huge_body", ["api-D"], code == 201,
            f"約 2 MB の本文は {code}" if code else "約 2 MB の本文は、送りきる前に接続を切られた（読まずに 413 で閉じた）")

        # 管理者のふり：ヘッダーを付けるだけ
        code, b = api.json("GET", "/admin/gifts", headers={**ALICE, "X-Role": "admin"})
        add("fake_admin", ["api-E"], code == 200, f"客のログインと X-Role: admin で {code}" + (f"。{len(b)} 件の一覧" if code == 200 else ""))

        # 受け取ったことの記録
        lines = api.audit.read_text(encoding="utf-8").splitlines() if api.audit.exists() else []
        redeem = [json.loads(x) for x in lines if '"redeem' in x]
        add("no_audit", ["recipient-R", "api-R"], not redeem,
            f"記録 {len(lines)} 行。受け取り（失敗を含む）の記録 {len(redeem)} 行")

        # SQL インジェクション（山田さんがいちばん心配したもの）
        gid = new_gift(api)
        code, _ = api.call("POST", f"/gifts/{gid}/redeem", {"code": "' OR '1'='1", "name": "attacker"})
        add("sql_injection", ["db-T"], code == 200, f"コードに ' OR '1'='1 を入れると {code}（どちらの版も、SQL は ? で値を渡している）")
    finally:
        api.stop()
    return res


if __name__ == "__main__":
    versions = sys.argv[1:] or list(APPS)
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for v in versions:
        out[v] = probes(v)
        for r in out[v]:
            print(f"{v:8} {r['probe']:15} {'通った' if r['attack_worked'] else '防げた'}  {r['evidence']}")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
