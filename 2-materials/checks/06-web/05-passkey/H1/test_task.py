"""A01-WEB-005-H1 のチェック内容。値は RFC 4226 の付録 D と RFC 6238 の付録 B のもの。"""

from helpers import load

SEED = b"12345678901234567890"
SEED32 = SEED + b"123456789012"
SEED64 = SEED * 3 + b"1234"


def test_1_HOTP():
    O = load("otp")
    want = ["755224", "287082", "359152", "969429", "338314", "254676", "287922", "162583", "399871", "520489"]
    assert [O.hotp(SEED, c) for c in range(10)] == want


def test_2_TOTP():
    O = load("otp")
    table = {59: ("94287082", "46119246", "90693936"),
             1111111109: ("07081804", "68084774", "25091201"),
             1111111111: ("14050471", "67062674", "99943326"),
             1234567890: ("89005924", "91819424", "93441116"),
             2000000000: ("69279037", "90698825", "38618901"),
             20000000000: ("65353130", "77737706", "47863826")}
    for t, (a, b, c) in table.items():
        assert O.totp(SEED, t, digits=8) == a, t
        assert O.totp(SEED32, t, digits=8, algo="sha256") == b, t
        assert O.totp(SEED64, t, digits=8, algo="sha512") == c, t
    assert O.totp(SEED, 59) == "287082", "6桁なら下の6桁"


def test_3_base32():
    O = load("otp")
    assert O.from_base32("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ") == SEED
    assert O.from_base32("gezd gnbv gy3t qojq gezd gnbv gy3t qojq") == SEED
    assert O.from_base32("MFRGG") == b"abc", "= を省いた形も読む"


def test_4_確かめ():
    O = load("otp")
    t = 1111111111
    now_code = O.totp(SEED, t)
    used = set()
    assert O.verify(SEED, now_code, t, used) == t // 30
    assert O.verify(SEED, now_code, t, used) is None, "同じコードを2回受け付けない"
    assert O.verify(SEED, O.totp(SEED, t - 30), t, set()) == t // 30 - 1, "1つ前の区切りは受け付ける"
    assert O.verify(SEED, O.totp(SEED, t + 30), t, set()) == t // 30 + 1
    assert O.verify(SEED, O.totp(SEED, t - 60), t, set()) is None, "2つ前は受け付けない"
    assert O.verify(SEED, O.totp(SEED, t - 60), t, set(), window=2) is not None
    for bad in ("", "12345", "1234567", "abcdef", None):
        assert O.verify(SEED, bad, t, set()) is None


def test_5_回数の制限():
    O = load("otp")
    g = O.Lockout(3)
    assert g.attempt(False) is False and g.attempt(True) is True, "成功したら数え直す"
    g.attempt(False)
    g.attempt(False)
    assert not g.locked
    g.attempt(False)
    assert g.locked
    assert g.attempt(True) is False, "止まったら、正しいコードでも通さない"
