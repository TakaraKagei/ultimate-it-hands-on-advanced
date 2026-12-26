"""11-08 の実験。

    python 11-sec/08-incident/tools/ir_lab.py preserve   # 記録を evidence/ に写し、SHA-256 の一覧を作る
    python 11-sec/08-incident/tools/ir_lab.py verify     # 一覧と今の中身が同じか確かめる
    python 11-sec/08-incident/tools/ir_lab.py contain    # 4 つの封じ込め方を試し、fixtures/containment.json に書く
"""

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
from app.service import Service  # noqa: E402

ATTACKS = [  # 攻撃者が次にやろうとすること
    ("盗んだパスワードで、もう一度ログイン（新しい IP）", lambda s: s.login("sato", "stolen-pass", "203.0.113.200")),
    ("盗んだセッションを、同じ IP で使う", lambda s: s.use_session("s_9c1e", "203.0.113.42")),
    ("盗んだセッションを、新しい IP で使う", lambda s: s.use_session("s_9c1e", "203.0.113.200")),
    ("作った API トークンで、会員の一覧を持ち出す（新しい IP）", lambda s: s.use_token("tok_7f3a", "203.0.113.201")),
    ("転送の決まりで、佐藤さんに届いたメールを受け取る", lambda s: s.new_mail("sato")),
    ("会員 0123 のセッションを使う", lambda s: s.use_session("s_41aa", "203.0.113.17")),
    ("会員 0456 のパスワードで、もう一度ログイン", lambda s: s.login("member0456", "stolen-456", "203.0.113.202")),
]
COMPROMISED = ["sato", "member0123", "member0456"]
BAD_IPS = ["203.0.113.5", "203.0.113.17", "203.0.113.42", "203.0.113.88", "198.51.100.23"]


def p_nothing(s):
    pass


def p_password(s):                       # 実際にやったこと：佐藤さんのパスワードだけ変えた
    s.change_password("sato")


def p_password_ip(s):                    # ＋見つけた IP を遮断
    p_password(s)
    for ip in BAD_IPS:
        s.block_ip(ip)


def p_full(s):                           # 乗っ取られた全員について、入口を全部閉じる
    for u in COMPROMISED:
        s.change_password(u, revoke_sessions=True)
        s.revoke_tokens(u)
        s.delete_mail_rules(u)
    s.require_mfa("sato")
    for ip in BAD_IPS:
        s.block_ip(ip)


PLAYBOOKS = [("何もしない", p_nothing), ("佐藤さんのパスワードだけ変える", p_password),
             ("パスワード＋IP の遮断", p_password_ip), ("全員の入口を全部閉じる", p_full)]


def contain():
    out = []
    for name, fn in PLAYBOOKS:
        s = Service()
        fn(s)
        res = [{"attack": a, "result": f(s) if isinstance(f(s), str) else "forwarded:" + ",".join(f(s))} for a, f in ATTACKS]
        out.append({"playbook": name, "results": res, "still_open": sum(r["result"] == "ok" or r["result"].startswith("forwarded") for r in res),
                    "legit_ok": s.legit()})
    (L / "fixtures" / "containment.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for o in out:
        print(f"{o['playbook']:20} 開いたまま {o['still_open']}/{len(ATTACKS)}  ふだんの利用 {o['legit_ok']}")
        for r in o["results"]:
            print("    ", r["result"], r["attack"])


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def preserve():
    ev = L / "evidence"
    ev.mkdir(exist_ok=True)
    rows = []
    for p in sorted((L / "logs").iterdir()):
        dst = ev / p.name
        shutil.copy2(p, dst)
        dst.chmod(0o444)                                   # 書きかえないように、読むだけにする
        rows.append({"file": p.name, "bytes": p.stat().st_size, "sha256": sha256(dst)})
    manifest = {"collected_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "collected_by": "（自分の名前）",
                "source": "logs/", "files": rows}
    (ev / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=1))


def verify():
    ev = L / "evidence"
    m = json.loads((ev / "manifest.json").read_text(encoding="utf-8"))
    ok = True
    for r in m["files"]:
        same = sha256(ev / r["file"]) == r["sha256"]
        ok &= same
        print("同じ" if same else "違う！", r["file"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    {"preserve": preserve, "verify": verify, "contain": contain}[sys.argv[1]]()
