"""01章04の練習用データ data/register.bin を作る（制作者向け。学習者は使わない）。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-004/experiment/make_data.py

フレームの形式は 1-workspace/01-comp/04-binary/spec.md。架空のデータ。
答え合わせ用の「本当の集計」を truth.json に書く。
"""

import json
import struct
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "1-workspace/01-comp/04-binary/data/register.bin"
TRUTH = Path(__file__).with_name("truth.json")

MENU = {1001: 450, 1002: 520, 1003: 480, 2001: 560, 2002: 380, 3001: 1680, 9001: 89800}
START = 1782864000   # 2026-07-01 00:00:00 UTC（日本時間 09:00）


def frame(kind, flags, payload):
    body = bytes([(2 << 4) | flags, kind]) + struct.pack(">H", len(payload)) + payload
    return b"KM" + body + struct.pack("<I", zlib.crc32(body))


def main():
    rng = np.random.default_rng(2026)
    frames = []
    truth = {"sales": 0, "refund_frames": 0, "test_frames": 0, "member_frames": 0, "resent": 0,
             "by_store": {}, "items": {}, "heartbeats": 0, "low_paper": []}
    t = START
    for _ in range(1500):
        t += int(rng.integers(5, 40))
        store = int(rng.choice([101, 102, 103]))
        reg = int(rng.integers(1, 3))
        if rng.random() < 0.08:
            low = rng.random() < 0.15
            drawer = rng.random() < 0.1
            battery = int(rng.integers(3, 16))
            status = int(low) | (int(drawer) << 1) | (battery << 4)
            frames.append((frame(2, 0, struct.pack(">IHBB", t, store, reg, status)), None))
            truth["heartbeats"] += 1
            if low:
                truth["low_paper"].append([store, reg])
            continue
        k = int(rng.integers(1, 5))
        refund = rng.random() < 0.05
        member = rng.random() < 0.4
        test = rng.random() < 0.02
        resent = rng.random() < 0.03
        items = b""
        amount = 0
        lines = []
        codes = list(MENU)
        for _ in range(k):
            code = int(rng.choice(codes, p=[0.3, 0.25, 0.15, 0.1, 0.12, 0.075, 0.005]))
            qty = int(rng.integers(1, 4))
            if refund and rng.random() < 0.6:
                qty = -qty
            price = MENU[code]
            items += struct.pack(">Hb", code, qty) + price.to_bytes(3, "big")
            amount += qty * price
            lines.append((code, qty))
        flags = int(refund and any(q < 0 for _, q in lines)) | (int(member) << 1) | (int(test) << 2) | (int(resent) << 3)
        payload = struct.pack(">IHBB", t, store, reg, k) + items
        frames.append((frame(1, flags, payload), (store, amount, lines, flags)))

    # 一部のフレームを壊す（電波の雑音）。壊したものは集計に入らない
    blob = bytearray()
    broken = 0
    for data, info in frames:
        data = bytearray(data)
        if rng.random() < 0.012:
            pos = int(rng.integers(2, len(data)))
            data[pos] ^= 1 << int(rng.integers(0, 8))
            broken += 1
            info = None
        blob += data
        if info is None:
            continue
        store, amount, lines, flags = info
        if flags & 4:
            truth["test_frames"] += 1
            continue
        truth["sales"] += amount
        truth["by_store"][str(store)] = truth["by_store"].get(str(store), 0) + amount
        truth["refund_frames"] += flags & 1
        truth["member_frames"] += (flags >> 1) & 1
        truth["resent"] += (flags >> 3) & 1
        for code, qty in lines:
            truth["items"][str(code)] = truth["items"].get(str(code), 0) + qty
    truth["frames"] = len(frames)
    truth["broken"] = broken
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(bytes(blob))
    TRUTH.write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(blob), "bytes", len(frames), "frames", broken, "broken", truth["sales"], "yen")


if __name__ == "__main__":
    main()
