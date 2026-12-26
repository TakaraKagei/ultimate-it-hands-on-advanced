"""楕円曲線 P-256 の ECDSA（練習用。標準ライブラリだけ）。

速さや、時間で秘密がもれない作り（定数時間）は考えていない。本物のサービスでは、よく使われているライブラリを使う。
"""

import hashlib
import secrets

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = 0xffffffff00000001000000000000000000000000fffffffffffffffffffffffc
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551


def on_curve(pt):
    x, y = pt
    return (y * y - (x * x * x + A * x + B)) % P == 0


def add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2 and (y1 + y2) % P == 0:
        return None
    if p1 == p2:
        lam = (3 * x1 * x1 + A) * pow(2 * y1, -1, P) % P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, P) % P
    x3 = (lam * lam - x1 - x2) % P
    return x3, (lam * (x1 - x3) - y1) % P


def mul(k, pt):
    out = None
    while k:
        if k & 1:
            out = add(out, pt)
        pt = add(pt, pt)
        k >>= 1
    return out


def keygen():
    d = secrets.randbelow(N - 1) + 1
    return d, mul(d, G)


def _der_int(v):
    b = v.to_bytes((v.bit_length() + 8) // 8, "big")
    return b"\x02" + bytes([len(b)]) + b


def der_encode(r, s):
    body = _der_int(r) + _der_int(s)
    return b"\x30" + bytes([len(body)]) + body


def der_decode(sig):
    if len(sig) < 8 or sig[0] != 0x30 or sig[1] != len(sig) - 2 or sig[2] != 0x02:
        raise ValueError("DER の ECDSA の署名ではない")
    lr = sig[3]
    r = int.from_bytes(sig[4:4 + lr], "big")
    i = 4 + lr
    if sig[i] != 0x02 or i + 2 + sig[i + 1] != len(sig):
        raise ValueError("DER の ECDSA の署名ではない")
    s = int.from_bytes(sig[i + 2:], "big")
    return r, s


def sign(d, msg):
    z = int.from_bytes(hashlib.sha256(msg).digest(), "big")
    while True:
        k = secrets.randbelow(N - 1) + 1
        r = mul(k, G)[0] % N
        s = pow(k, -1, N) * (z + r * d) % N
        if r and s:
            return der_encode(r, s)


def verify(pub, msg, sig):
    """pub は (x, y)、sig は DER。正しければ True。"""
    try:
        r, s = der_decode(sig)
    except (ValueError, IndexError):
        return False
    if not (0 < r < N and 0 < s < N) or not on_curve(pub):
        return False
    z = int.from_bytes(hashlib.sha256(msg).digest(), "big")
    w = pow(s, -1, N)
    pt = add(mul(z * w % N, G), mul(r * w % N, pub))
    return pt is not None and pt[0] % N == r
