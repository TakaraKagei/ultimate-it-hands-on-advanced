"""ワンタイムパスワード（HOTP・TOTP）と、失敗の回数の制限（A01-WEB-005-H1 の模範解答）。"""

import base64
import hashlib
import hmac

ALGOS = {"sha1": hashlib.sha1, "sha256": hashlib.sha256, "sha512": hashlib.sha512}


def from_base32(s):
    """認証アプリに登録する形（base32、空白や小文字、= の省略を許す）→ バイト列。"""
    s = s.replace(" ", "").upper()
    return base64.b32decode(s + "=" * (-len(s) % 8))


def hotp(key, counter, digits=6, algo="sha1"):
    mac = hmac.new(key, counter.to_bytes(8, "big"), ALGOS[algo]).digest()
    off = mac[-1] & 0x0F
    code = int.from_bytes(mac[off:off + 4], "big") & 0x7FFFFFFF
    return str(code % 10 ** digits).zfill(digits)


def totp(key, t, step=30, digits=6, algo="sha1", t0=0):
    return hotp(key, int((t - t0) // step), digits, algo)


def verify(key, code, t, used, window=1, step=30, digits=6, algo="sha1"):
    """今の時間の区切りと、前後 window 個の区切りで合うかを見る。合えば、その区切りの番号を返し used に入れる。
    合わない、または一度使った区切りなら None。"""
    if not (isinstance(code, str) and code.isdigit() and len(code) == digits):
        return None
    now = int(t // step)
    for c in [now] + [now - i for i in range(1, window + 1)] + [now + i for i in range(1, window + 1)]:
        if hmac.compare_digest(hotp(key, c, digits, algo), code):
            if c in used:
                return None
            used.add(c)
            return c
    return None


class Lockout:
    """続けて max_failures 回まちがえたら、止める。成功したら数え直す。"""

    def __init__(self, max_failures=10):
        self.max_failures = max_failures
        self.failures = 0

    @property
    def locked(self):
        return self.failures >= self.max_failures

    def attempt(self, ok):
        """止まっていれば False（ok でも通さない）。そうでなければ ok を返し、数を更新する。"""
        if self.locked:
            return False
        self.failures = 0 if ok else self.failures + 1
        return ok
