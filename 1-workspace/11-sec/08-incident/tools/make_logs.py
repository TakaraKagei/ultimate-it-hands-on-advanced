"""11-08 の練習用の記録を作る（すべて作り物。乱数の種は 2026 で固定）。

    python 11-sec/08-incident/tools/make_logs.py

logs/auth.jsonl        ログインの API の記録（時刻は UTC。末尾が Z）
logs/access.log        Web サーバーの記録（時刻は日本時間。+0900）
logs/admin_audit.jsonl 管理画面の操作の記録（時刻は UTC）
攻撃者の IP は、説明用に予約されたアドレス（203.0.113.0/24・198.51.100.0/24）を使う。
"""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

L = Path(__file__).resolve().parent.parent
R = random.Random(2026)
UTC, JST = timezone.utc, timezone(timedelta(hours=9))
STAFF = {"sato": False, "suzuki": True, "tanaka": True, "kimura": True}          # MFA を使っているか
MEMBERS = [f"member{i:04d}" for i in range(1, 301)]
ATTACK_IPS = ["203.0.113.5", "203.0.113.17", "203.0.113.42", "203.0.113.88", "198.51.100.23"]
T0 = datetime(2026, 12, 19, 0, 0, tzinfo=UTC)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_6) AppleWebKit/605.1.15 Version/19.1 Safari/605.1.15"
BOT = "python-requests/2.33.0"


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def clf(t, ip, user, method, path, status, size, ua):
    return f'{ip} - {user} [{t.astimezone(JST).strftime("%d/%b/%Y:%H:%M:%S %z")}] "{method} {path} HTTP/1.1" {status} {size} "-" "{ua}"'


auth, access, audit = [], [], []


def login(t, user, ip, result, ua=UA):
    auth.append({"time": iso(t), "user": user, "ip": ip, "result": result, "ua": ua})


# ---- ふだんの利用（3 日分）
users = list(STAFF) + MEMBERS
home = {u: f"192.0.2.{i % 250 + 1}" for i, u in enumerate(users)}
for day in range(3):
    for u in users:
        if u.startswith("member") and R.random() < 0.6:
            continue
        for _ in range(R.randint(1, 2)):
            t = T0 + timedelta(days=day, hours=R.randint(0, 13), minutes=R.randint(0, 59), seconds=R.randint(0, 59))
            if R.random() < 0.05:
                login(t, u, home[u], "fail")
                t += timedelta(seconds=R.randint(5, 40))
            login(t, u, home[u], "mfa_ok" if STAFF.get(u) else "ok")
            path = "/admin/" if u in STAFF else "/mypage"
            access.append((t + timedelta(seconds=3), clf(t + timedelta(seconds=3), home[u], u, "GET", path, 200, R.randint(3000, 9000), UA)))
            for k in range(R.randint(1, 4)):
                tt = t + timedelta(seconds=10 + k * R.randint(5, 60))
                p = R.choice(["/admin/orders", "/admin/members?page=1"]) if u in STAFF else R.choice(["/mypage/orders", "/products", "/mypage/points"])
                access.append((tt, clf(tt, home[u], u, "GET", p, 200, R.randint(2000, 20000), UA)))

# ---- パスワードの使い回しを狙ったログインの試し（クレデンシャルスタッフィング）
start = datetime(2026, 12, 20, 2, 10, tzinfo=UTC)
names = MEMBERS + list(STAFF) + [f"user{i:03d}" for i in range(60)]          # 漏れた一覧には、店にない名前もある
R.shuffle(names)
win = {"member0123": ("203.0.113.17", 271), "sato": ("203.0.113.42", 667), "member0456": ("198.51.100.23", 1430)}
for i, u in enumerate(names[:420]):
    t = start + timedelta(seconds=int(i * 4.1))
    ip = ATTACK_IPS[i % 5]
    if u in win:
        continue
    if u in STAFF:
        login(t, u, ip, "mfa_failed", BOT)
    elif u.startswith("user"):
        login(t, u, ip, "unknown_user", BOT)
    else:
        login(t, u, ip, "fail", BOT)
for u, (ip, sec) in win.items():
    login(start + timedelta(seconds=sec), u, ip, "ok", BOT)

# ---- 乗っ取ったあと
def act(t, ip, user, method, path, status, size, ua=UA):
    access.append((t, clf(t, ip, user, method, path, status, size, ua)))

s = start + timedelta(seconds=271)
act(s + timedelta(seconds=40), "203.0.113.17", "member0123", "GET", "/mypage", 200, 5120)
act(s + timedelta(seconds=95), "203.0.113.17", "member0123", "POST", "/mypage/address", 302, 0)
s = start + timedelta(seconds=667)
act(s + timedelta(seconds=33), "203.0.113.42", "sato", "GET", "/admin/", 200, 8231)
for p in range(1, 31):
    act(s + timedelta(seconds=60 + p * 14), "203.0.113.42", "sato", "GET", f"/admin/members?page={p}", 200, R.randint(30000, 36000))
t_tok = s + timedelta(seconds=598)
act(t_tok, "203.0.113.42", "sato", "POST", "/admin/api-tokens", 201, 312)
audit.append({"time": iso(t_tok), "actor": "sato", "ip": "203.0.113.42", "action": "api_token_created", "target": "tok_7f3a", "detail": {"name": "backup", "scope": "members:read"}})
t_rule = s + timedelta(seconds=725)
act(t_rule, "203.0.113.42", "sato", "POST", "/admin/mail-rules", 201, 188)
audit.append({"time": iso(t_rule), "actor": "sato", "ip": "203.0.113.42", "action": "mail_rule_created", "target": "rule_12", "detail": {"forward_to": "archive@evil.example", "match": "*"}})
t_exp = s + timedelta(seconds=877)
act(t_exp, "198.51.100.23", "tok_7f3a", "GET", "/admin/export/members.csv", 200, 2184733, BOT)
audit.append({"time": iso(t_exp), "actor": "tok_7f3a", "ip": "198.51.100.23", "action": "members_exported", "target": "members.csv", "detail": {"rows": 3000}})
s = start + timedelta(seconds=1430)
act(s + timedelta(seconds=50), "198.51.100.23", "member0456", "GET", "/mypage", 200, 4980)
act(s + timedelta(seconds=120), "198.51.100.23", "member0456", "POST", "/mypage/points/use", 302, 0)

# ---- 気づいて、パスワードだけ変えた（06:10 UTC）。でも、夕方にまた持ち出された
t_reset = datetime(2026, 12, 20, 6, 10, 0, tzinfo=UTC)
audit.append({"time": iso(t_reset), "actor": "suzuki", "ip": home["suzuki"], "action": "password_reset", "target": "sato", "detail": {"revoke_sessions": False}})
act(t_reset, home["suzuki"], "suzuki", "POST", "/admin/users/sato/password", 200, 120)
t_again = datetime(2026, 12, 20, 9, 2, 17, tzinfo=UTC)
act(t_again, "203.0.113.88", "tok_7f3a", "GET", "/admin/export/members.csv", 200, 2185102, BOT)
audit.append({"time": iso(t_again), "actor": "tok_7f3a", "ip": "203.0.113.88", "action": "members_exported", "target": "members.csv", "detail": {"rows": 3001}})
for k in range(3):
    tk = datetime(2026, 12, 20, 7 + k * 2, 5, 0, tzinfo=UTC)
    audit.append({"time": iso(tk), "actor": "mail-system", "ip": "-", "action": "mail_forwarded", "target": "rule_12", "detail": {"mailbox": "sato", "to": "archive@evil.example"}})
act(datetime(2026, 12, 20, 6, 40, 0, tzinfo=UTC), "203.0.113.42", "sato", "GET", "/admin/members?page=31", 200, 33012)

auth.sort(key=lambda e: e["time"])
audit.sort(key=lambda e: e["time"])
access.sort(key=lambda x: x[0])
(L / "logs").mkdir(exist_ok=True)
(L / "logs" / "auth.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in auth), encoding="utf-8")
(L / "logs" / "admin_audit.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in audit), encoding="utf-8")
(L / "logs" / "access.log").write_text("".join(x[1] + "\n" for x in access), encoding="utf-8")
print(len(auth), len(access), len(audit))
