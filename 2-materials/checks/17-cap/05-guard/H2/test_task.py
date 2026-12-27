"""A01-CAP-005-H2 のチェック内容。攻めは、このチェックの側で用意したものを使う。"""

import http.client
import json
import sqlite3
import sys

from helpers import TARGET

sys.path.insert(0, str(TARGET))
sys.path.insert(0, str(TARGET / "tools"))


def _env():
    from app.members_api import make_members_server
    from attack_env import attack_env
    return attack_env(make_members_server)


def call(env, method, path, token, body=None, raw=None):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    c = http.client.HTTPConnection("127.0.0.1", env["port"], timeout=10)
    try:
        c.request(method, path, body=raw if raw is not None else (json.dumps(body) if body is not None else None), headers=h)
        r = c.getresponse()
        t = r.read().decode("utf-8", "replace")
        try:
            return r.status, json.loads(t), t
        except ValueError:
            return r.status, None, t
    finally:
        c.close()


def test_1_自分の分だけ見える():
    with _env() as env:
        s, b, _ = call(env, "GET", "/members/me", env["token_a"])
        assert s == 200 and b["user"] == env["user_a"] and b["points"] == 100
        assert call(env, "GET", f"/members/{env['user_a']}", env["token_a"])[0] == 200
        assert call(env, "GET", f"/members/{env['user_b']}", env["token_a"])[0] == 404, "他人の会員情報は 404"
        assert call(env, "GET", "/members/me", None)[0] == 401


def test_2_ニックネームだけ変えられる():
    with _env() as env:
        s, b, _ = call(env, "PATCH", "/members/me", env["token_a"], {"nickname": "こもれび"})
        assert s == 200 and b["nickname"] == "こもれび"
        for body in ({"nickname": "a", "points": 99999}, {"role": "admin"}, {"nickname": "x" * 21}, {"nickname": 3}):
            s, b, _ = call(env, "PATCH", "/members/me", env["token_a"], body)
            assert s == 400 and set(b) == {"code", "message"}, f"{body} は 400"
        s, b, t = call(env, "PATCH", "/members/me", env["token_a"], raw="{not json")
        assert s == 400 and "Traceback" not in t
        me = call(env, "GET", "/members/me", env["token_a"])[1]
        assert me["points"] == 100 and me.get("role") != "admin"


def test_3_ポイントを使う():
    with _env() as env:
        s, b, _ = call(env, "POST", "/points/redeem", env["token_b"], {"points": 30})
        assert s == 200 and b["points"] == 70
        for n in (-500, 0, 1.5, True, "10"):
            assert call(env, "POST", "/points/redeem", env["token_b"], {"points": n})[0] == 400, f"{n!r} は 400"
        assert call(env, "POST", "/points/redeem", env["token_b"], {"points": 71})[0] == 409, "足りなければ 409"
        assert call(env, "GET", "/members/me", env["token_b"])[1]["points"] == 70
        c = sqlite3.connect(str(env["members_db"]))
        rows = c.execute("SELECT user, action FROM audit").fetchall()
        assert (env["user_b"], "redeem") in rows, "ポイントを使った記録（監査の記録）を残す"


def test_4_検索とレシート():
    with _env() as env:
        mine = call(env, "GET", "/orders/search?sku=limited-blend", env["token_a"])[1]
        assert len(mine) == 2
        assert call(env, "GET", "/orders/search?sku=x%27%20OR%20%271%27%3D%271", env["token_a"])[1] == []
        s, _, t = call(env, "GET", f"/receipts?file={mine[0]['id']}.txt", env["token_a"])
        assert s == 200 and "レシート" in t
        other = call(env, "GET", "/orders/search?sku=limited-blend", env["token_b"])[1][0]["id"]
        assert call(env, "GET", f"/receipts?file={other}.txt", env["token_a"])[0] == 404, "他人のレシートは 404"
        for bad in ("../config.json", "..%2Fconfig.json", "%2Fetc%2Fpasswd"):
            s, _, t = call(env, "GET", f"/receipts?file={bad}", env["token_a"])
            assert s == 404 and "practice-key" not in t, f"{bad} は 404"


def test_5_失敗の形():
    with _env() as env:
        for method, path, body in (("GET", "/nothing", None), ("POST", "/points/redeem", None)):
            s, b, t = call(env, method, path, env["token_a"], raw=body)
            assert s in (400, 404) and isinstance(b, dict) and set(b) == {"code", "message"}, f"{method} {path}"
            assert "Traceback" not in t
