"""A01-DB-009-H1 の模範解答：書いたら消えない記録（WAL）。

1件の記録 = 見出し 8 バイト + 中身
  見出し：中身の長さ（4 バイト・リトルエンディアン）、中身の CRC32（4 バイト・リトルエンディアン）
  中身　：種類 1 バイト（b"P" = 書く、b"D" = 消す）、キーの長さ 4 バイト、キー、値の長さ 4 バイト、値
"""

import os
import struct
import zlib

HEAD = struct.Struct("<II")
LEN = struct.Struct("<I")
PUT, DEL = b"P", b"D"


def encode(op, key, value=b""):
    if op not in (PUT, DEL):
        raise ValueError(f"種類は P か D：{op!r}")
    body = op + LEN.pack(len(key)) + key + LEN.pack(len(value)) + value
    return HEAD.pack(len(body), zlib.crc32(body)) + body


def _body(body):
    op = body[:1]
    klen = LEN.unpack_from(body, 1)[0]
    key = body[5:5 + klen]
    vlen = LEN.unpack_from(body, 5 + klen)[0]
    value = body[9 + klen:9 + klen + vlen]
    if op not in (PUT, DEL) or 9 + klen + vlen != len(body):
        raise ValueError("中身の形がおかしい")
    return op, key, value


def decode(data):
    """先頭から読めるだけ読む。(記録のリスト, 正しく読めたバイト数)。

    見出しや中身が途中で切れている・CRC が合わない・中身の形がおかしいところで止まる。
    """
    out, pos = [], 0
    while pos + HEAD.size <= len(data):
        n, crc = HEAD.unpack_from(data, pos)
        body = data[pos + HEAD.size:pos + HEAD.size + n]
        if len(body) < n or zlib.crc32(body) != crc:
            break
        try:
            out.append(_body(body))
        except (ValueError, struct.error):
            break
        pos += HEAD.size + n
    return out, pos


def replay(records, state=None):
    """記録を順に当てた辞書（P は書く、D は消す）。"""
    state = {} if state is None else state
    for op, key, value in records:
        if op == PUT:
            state[key] = value
        else:
            state.pop(key, None)
    return state


class WAL:
    """sync は "always"（1件ごとに fsync）・"batch"（commit で fsync）・"never"。

    開くとき、読めない末尾を切り落とす。recovered は読めた記録、truncated は切り落としたバイト数。
    """

    def __init__(self, path, sync="always"):
        if sync not in ("always", "batch", "never"):
            raise ValueError(sync)
        self.path, self.sync = str(path), sync
        data = open(self.path, "rb").read() if os.path.exists(self.path) else b""
        self.recovered, good = decode(data)
        self.truncated = len(data) - good
        self.f = open(self.path, "ab")
        if self.truncated:
            self.f.truncate(good)
        self.size = good
        self.syncs = 0

    def append(self, op, key, value=b""):
        rec = encode(op, key, value)
        self.f.write(rec)
        self.size += len(rec)
        if self.sync == "always":
            self.commit()
        return len(rec)

    def commit(self):
        self.f.flush()
        os.fsync(self.f.fileno())
        self.syncs += 1

    def reset(self):
        """中身を空にする（SSTable に書き出したあと）。"""
        self.f.truncate(0)
        self.f.flush()
        os.fsync(self.f.fileno())
        self.size = 0

    def close(self):
        self.f.close()
