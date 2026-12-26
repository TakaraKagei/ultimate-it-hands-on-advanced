"""決済の鍵のサービス（の作りもの）。make_incident.py が作った keys.json を読み書きする。

    python 05-git/02-leak/tools/keyservice.py usage              # 鍵が使われた記録
    python 05-git/02-leak/tools/keyservice.py revoke <鍵>        # 無効にする
    python 05-git/02-leak/tools/keyservice.py issue              # 新しい鍵を出す
    python 05-git/02-leak/tools/keyservice.py check <鍵>         # 今使えるか
"""

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "out" / "incident" / "keys.json"
JST = timezone(timedelta(hours=9))


def load():
    if not PATH.exists():
        sys.exit("先に make_incident.py を動かしてください")
    return json.loads(PATH.read_text())


def save(d):
    PATH.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def short(k):
    return k[:13] + "…" + k[-4:]


cmd = sys.argv[1] if len(sys.argv) > 1 else "usage"
d = load()
if cmd == "usage":
    for u in d["usage"]:
        t = datetime.fromtimestamp(u["at"], JST).strftime("%m-%d %H:%M")
        print(f"{t}  {short(u['key'])}  {u['from']:<15} {u['what']}")
elif cmd == "check":
    k = next((k for k in d["keys"] if k["key"] == sys.argv[2]), None)
    print("使える" if k and k["status"] == "active" else "使えない（無効・知らない鍵）")
elif cmd == "revoke":
    for k in d["keys"]:
        if k["key"] == sys.argv[2]:
            k["status"] = "revoked"
    save(d)
    print("無効にしました：", short(sys.argv[2]))
elif cmd == "issue":
    new = "kmr_live_" + hashlib.sha256(f"uitho-demo-{len(d['keys'])}".encode()).hexdigest()[:32]
    d["keys"].append({"key": new, "status": "active", "owner": "こもれび本番"})
    save(d)
    print("新しい鍵：", new, "（環境変数やシークレットの置き場に入れる。Git には入れない）")
