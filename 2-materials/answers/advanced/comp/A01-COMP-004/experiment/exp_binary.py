"""01章04の図のための実験（1分ほど）。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-004/experiment/exp_binary.py
"""

import json
import struct
import sys
import time
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
DATA = ROOT / "1-workspace/01-comp/04-binary/data/register.bin"
sys.path.insert(0, str(HERE.parent))
import crc as K  # noqa: E402
import pos_frame as P  # noqa: E402


def corrupt(kind, data, rng):
    b = bytearray(data)
    n = len(b)
    if kind == "1ビット":
        i = int(rng.integers(0, n * 8)); b[i // 8] ^= 1 << (i % 8)
    elif kind == "2ビット":
        for i in rng.choice(n * 8, 2, replace=False):
            b[i // 8] ^= 1 << (int(i) % 8)
    elif kind == "隣のバイトの入れ替え":
        while True:
            i = int(rng.integers(0, n - 1))
            if b[i] != b[i + 1]:
                break
        b[i], b[i + 1] = b[i + 1], b[i]
    elif kind == "1バイトが0になる":
        while True:
            i = int(rng.integers(0, n))
            if b[i] != 0:
                break
        b[i] = 0
    elif kind == "続いた32ビット以内の雑音":
        start = int(rng.integers(0, n * 8 - 32))
        mask = int(rng.integers(1, 2 ** 32)) | 1 | (1 << 31)
        for k in range(32):
            if mask >> k & 1:
                i = start + k; b[i // 8] ^= 1 << (i % 8)
    elif kind == "バイトの値を±1ずつずらす":
        while True:
            i, j = (int(x) for x in rng.choice(n, 2, replace=False))
            if b[i] < 255 and b[j] > 0:
                break
        b[i] += 1; b[j] -= 1
    return bytes(b)


def main():
    data = DATA.read_bytes()
    out = {}
    # 1. エンディアン
    first = data[6:10]
    out["endian"] = {"bytes": first.hex(" "), "big": struct.unpack(">I", first)[0], "little": struct.unpack("<I", first)[0],
                     "byteorder": sys.byteorder}
    # 2. 誤りの見つけやすさ
    frames, errors = P.read_log(data)
    raw = []
    pos = 0
    while len(raw) < 400:
        try:
            _, nxt = P.parse_frame(data, pos)
            raw.append(data[pos + 2:nxt - 4])     # CRC で守られている部分
            pos = nxt
        except P.FrameError:
            pos = data.find(b"KM", pos + 1)
    rng = np.random.default_rng(0)
    kinds = ["1ビット", "2ビット", "続いた32ビット以内の雑音", "1バイトが0になる", "隣のバイトの入れ替え", "バイトの値を±1ずつずらす"]
    det = {}
    for kd in kinds:
        s8 = c32 = 0
        trials = 4000
        for t in range(trials):
            body = raw[t % len(raw)]
            bad = corrupt(kd, body, rng)
            s8 += K.detects(K.sum8, body, bad)
            c32 += K.detects(zlib.crc32, body, bad)
        det[kd] = {"sum8": s8 / trials, "crc32": c32 / trials}
        print(kd, det[kd], flush=True)
    out["detect"] = det
    # 3. 速さ
    sp = {}
    for name, fn in (("1ビットずつ（Python）", K.crc32_bitwise), ("表を使う（Python）", K.crc32_table), ("zlib.crc32（C）", zlib.crc32)):
        ts = []
        for _ in range(3 if "Python" in name else 50):
            t0 = time.perf_counter(); fn(data); ts.append((time.perf_counter() - t0) / len(data) * 1e9)
        sp[name] = float(np.median(ts))
    out["speed"] = sp
    print(sp)
    # 4. 読み直し
    naive = 0
    pos = 0
    while pos < len(data):
        try:
            _, pos = P.parse_frame(data, pos)
            naive += 1
        except P.FrameError:
            break
    out["recover"] = {"naive": naive, "resync": len(frames), "errors": errors, "total": 1500}
    print(out["recover"])
    (HERE / "binary.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
