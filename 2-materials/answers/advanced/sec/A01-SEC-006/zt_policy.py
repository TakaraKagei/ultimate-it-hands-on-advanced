"""A01-SEC-006-H1 の模範解答：ゼロトラストの入口の判定（人・端末・状態・決まりを、要求のたびに確かめる）。"""

import base64
import hashlib
import hmac
import json

ORDER = ["no_token", "token_malformed", "token_bad_signature", "token_expired", "device_mismatch", "unknown_device",
         "bad_device_proof", "device_posture", "no_policy", "group", "ok"]


def _b64e(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def make_token(key, claims):
    """"<base64url の JSON>.<HMAC-SHA256 の16進>"。JSON はキーの順に並べる。"""
    body = _b64e(json.dumps(claims, sort_keys=True).encode())
    return body + "." + hmac.new(key, body.encode(), hashlib.sha256).hexdigest()


def verify_token(key, token, now):
    """(claims か None, 理由)。理由は "token_malformed"・"token_bad_signature"・"token_expired"・"ok"。"""
    parts = token.split(".")
    if len(parts) != 2:
        return None, "token_malformed"
    body, sig = parts
    if not hmac.compare_digest(sig, hmac.new(key, body.encode(), hashlib.sha256).hexdigest()):
        return None, "token_bad_signature"
    try:
        claims = json.loads(_b64d(body))
    except ValueError:
        return None, "token_malformed"
    if now >= claims["exp"]:
        return None, "token_expired"
    return claims, "ok"


def device_proof(device_key_hex, method, path, ts):
    return hmac.new(bytes.fromhex(device_key_hex), f"{method} {path} {ts}".encode(), hashlib.sha256).hexdigest()


def decide(req, devices, policy, idp_key, now, min_os=15, skew=30):
    """(状態のコード, 理由)。req は {"path", "token", "device", "device_time", "device_proof"}（ないものは空）。
    順に：トークンなし 401 no_token → トークンの確認（401）→ 端末の名前がトークンと違う 403 device_mismatch →
    登録のない端末 403 unknown_device → 端末の証明（時刻のずれ skew 秒以内・HMAC が合う）403 bad_device_proof →
    OS が min_os 未満か暗号化なし 403 device_posture → 資源の決まりがない 403 no_policy → グループが重ならない 403 group →
    200 ok。資源は path の最初の部分。"""
    if not req.get("token"):
        return 401, "no_token"
    claims, why = verify_token(idp_key, req["token"], now)
    if not claims:
        return 401, why
    if req.get("device") != claims["device"]:
        return 403, "device_mismatch"
    d = devices.get(req["device"])
    if not d:
        return 403, "unknown_device"
    ts = str(req.get("device_time", ""))
    good = device_proof(d["key"], "GET", req["path"], ts)
    if not (ts.isdigit() and abs(now - int(ts)) <= skew and hmac.compare_digest(req.get("device_proof", ""), good)):
        return 403, "bad_device_proof"
    if d["os"] < min_os or not d["disk_encrypted"]:
        return 403, "device_posture"
    pol = policy.get(req["path"].strip("/").split("/")[0])
    if not pol:
        return 403, "no_policy"
    if not set(claims["groups"]) & set(pol["groups"]):
        return 403, "group"
    return 200, "ok"
