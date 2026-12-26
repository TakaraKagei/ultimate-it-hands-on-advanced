"""コンテナの中で動かす実験（exp_passkey.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import shutil
import sys
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/web/A01-WEB-005"


def main():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/06-web/05-passkey", WS)
    for f in ("otp.py", "webauthn.py"):
        shutil.copy(f"{SOL}/{f}", WS)
    sys.path.insert(0, WS)
    sys.path.insert(0, WS + "/tools")
    import scenarios as S  # noqa: E402
    from lib import p256  # noqa: E402
    out = {"stuffing": S.stuffing(), "phish_totp": S.phish_totp(), "phish_passkey": S.phish_passkey(),
           "clone": S.clone()}
    out["brute_w1"] = [S.brute(seed=s, seconds=36000) for s in range(1, 31)]
    out["brute_w10"] = [S.brute(seed=s, window=10, seconds=36000) for s in range(1, 31)]
    out["brute_lock100"] = [S.brute(seed=s, lock=100) for s in range(1, 6)]
    t0 = time.perf_counter()
    d, q = p256.keygen()
    sig = p256.sign(d, b"x")
    for _ in range(20):
        p256.verify(q, b"x", sig)
    out["verify_ms"] = round((time.perf_counter() - t0) / 20 * 1000, 2)
    print(json.dumps(out, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
