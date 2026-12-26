"""OAuth 2.0 の認可コードフローと PKCE の、アプリ側（A01-WEB-004-H1 の模範解答）。"""

import base64
import hashlib
import re
import secrets
from urllib.parse import parse_qs, urlencode, urlparse

UNRESERVED = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")


def b64url(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def make_verifier(nbytes=32):
    """ランダムな code_verifier。32バイトなら43文字。"""
    v = b64url(secrets.token_bytes(nbytes))
    if not UNRESERVED.match(v):
        raise ValueError("code_verifier は43〜128文字")
    return v


def challenge(verifier):
    """S256：BASE64URL(SHA256(ASCII(verifier)))。"""
    if not UNRESERVED.match(verifier):
        raise ValueError("code_verifier は、英数字と - . _ ~ の43〜128文字")
    return b64url(hashlib.sha256(verifier.encode("ascii")).digest())


def authorize_url(endpoint, client_id, redirect_uri, scope, state, nonce, code_challenge):
    q = {"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri, "scope": scope,
         "state": state, "nonce": nonce, "code_challenge": code_challenge, "code_challenge_method": "S256"}
    return endpoint + "?" + urlencode(q)


def parse_callback(url, expected_state):
    """戻ってきた URL から code を取り出す。state が違えば ValueError、error があれば PermissionError。"""
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    if "error" in q:
        raise PermissionError(q["error"] + (": " + q["error_description"] if "error_description" in q else ""))
    if not expected_state or q.get("state") != expected_state:
        raise ValueError("state が違う（ほかの人が始めたログインかもしれない）")
    if "code" not in q:
        raise ValueError("code がない")
    return q["code"]


def token_request(code, redirect_uri, client_id, verifier):
    return {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri,
            "client_id": client_id, "code_verifier": verifier}


def refresh_request(refresh_token, client_id):
    return {"grant_type": "refresh_token", "refresh_token": refresh_token, "client_id": client_id}
