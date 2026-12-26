"""ブラウザとアプリの代わりに、ログインを最初から最後まで進め、行き来したメッセージを見せる。
あなたの oauthclient.py と idtoken.py を使う。

    python3 tools/flow.py 9000 [--user alice] [--refresh] [--revoke]
"""

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import idtoken  # noqa: E402
import oauthclient as oc  # noqa: E402

CLIENT, REDIRECT = "shop-app", "http://127.0.0.1:8001/callback"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(url, headers=None):
    op = urllib.request.build_opener(NoRedirect)
    try:
        with op.open(urllib.request.Request(url, headers=headers or {})) as r:
            return r.status, dict(r.headers.items()), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), e.read()


def post(url, form):
    req = urllib.request.Request(url, data=urlencode(form).encode(), method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def short(s, n=24):
    return s if len(s) <= n else s[:n] + "…"


def main(port, *opts):
    o = list(opts)
    user = o[o.index("--user") + 1] if "--user" in o else "alice"
    iss = f"http://127.0.0.1:{port}"
    conf = json.loads(get(iss + "/.well-known/openid-configuration")[2])
    keys = json.loads(get(conf["jwks_uri"])[2])
    verifier, state, nonce = oc.make_verifier(), oc.b64url(__import__("secrets").token_bytes(16)), "n-" + oc.make_verifier()[:16]
    url = oc.authorize_url(conf["authorization_endpoint"], CLIENT, REDIRECT, "openid profile", state, nonce,
                           oc.challenge(verifier))
    print("1. ブラウザを、ログインのサービスへ：", short(url, 120))
    status, hd, _ = get(url + "&user=" + user)
    print(f"2. ログインが済み、{status} でアプリへ戻る：", short(hd["Location"], 120))
    code = oc.parse_callback(hd["Location"], state)
    status, tok = post(conf["token_endpoint"], oc.token_request(code, REDIRECT, CLIENT, verifier))
    print(f"3. アプリが code と code_verifier を送る → {status}：",
          {k: short(str(v)) for k, v in tok.items()})
    header, claims, _, _ = idtoken.decode(tok["id_token"])
    print("4. ID トークンの中身：", header, claims)
    print("   確かめた結果：", idtoken.verify(tok["id_token"], keys, iss, CLIENT, nonce, time.time())["sub"])
    status, _, body = get(conf["userinfo_endpoint"], {"Authorization": "Bearer " + tok["access_token"]})
    print(f"5. アクセストークンで userinfo → {status}：", body.decode())
    if "--refresh" in o:
        status, new = post(conf["token_endpoint"], oc.refresh_request(tok["refresh_token"], CLIENT))
        print(f"6. リフレッシュトークンで更新 → {status}：新しいリフレッシュトークン {short(new.get('refresh_token', '-'))}")
        status, again = post(conf["token_endpoint"], oc.refresh_request(tok["refresh_token"], CLIENT))
        print(f"7. 古いリフレッシュトークンをもう一度 → {status}：", again)
        tok = new if "access_token" in new else tok
    if "--revoke" in o:
        print("8. 取り消し →", post(conf["revocation_endpoint"], {"token": tok["refresh_token"]})[0])
        status, _, body = get(conf["userinfo_endpoint"], {"Authorization": "Bearer " + tok["access_token"]})
        print(f"9. 取り消したあとの userinfo → {status}：", body.decode())


if __name__ == "__main__":
    main(*sys.argv[1:])
