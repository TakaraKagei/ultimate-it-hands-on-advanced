"""後輩の山田さんが書いた、レジのログの集計（A01-COMP-004-R1 で調べる対象）。

山田さんの報告：「7月1日の売上の合計を出しました。CRCも確かめているので、正しいはずです」

    python review/buggy_total.py

形式は spec.md。
"""

import struct
import zlib
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "register.bin"


def main():
    data = DATA.read_bytes()
    pos = 0
    total = 0
    count = 0
    while pos + 6 <= len(data):
        if data[pos:pos + 2] != b"KM":
            pos = data.find(b"KM", pos + 1)
            if pos < 0:
                break
            continue
        vf, kind, n = struct.unpack_from(">BBH", data, pos + 2)
        end = pos + 6 + n
        if end + 4 > len(data):
            break
        (crc,) = struct.unpack_from("<I", data, end)
        if zlib.crc32(data[pos + 2:end]) != crc:
            pos += 1
            continue
        if kind == 1:
            body = data[pos + 6:end]
            t, store, reg, k = struct.unpack_from(">IHBB", body, 0)
            for i in range(k):
                off = 8 + 6 * i
                code, qty = struct.unpack_from(">HB", body, off)
                price = int.from_bytes(body[off + 3:off + 6], "big")
                total += qty * price
            count += 1
        pos = end + 4
    print(f"売上のフレーム：{count}件")
    print(f"売上の合計：{total:,}円")


if __name__ == "__main__":
    main()
