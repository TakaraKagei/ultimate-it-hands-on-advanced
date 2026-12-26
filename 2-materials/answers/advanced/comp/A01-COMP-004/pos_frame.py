"""こもれびレジのフレームを読み書きする（A01-COMP-004-H1 の模範解答）。形式は spec.md。"""

import struct
import zlib

MAGIC = b"KM"
HEAD = struct.Struct(">BBH")          # 版と印・種類・中身の長さ
SALE = struct.Struct(">IHBB")         # 時刻・店・レジ・品目の数
ITEM = struct.Struct(">Hb")           # 商品コード・数量（符号つき）。単価の3バイトは別に読む
CHECK = struct.Struct(">IHBB")        # 時刻・店・レジ・状態


class FrameError(ValueError):
    """フレームが読めないとき。reason は "magic"・"short"・"crc"・"format" のどれか。"""

    def __init__(self, reason, pos):
        super().__init__(f"{pos}バイト目のフレームが読めません：{reason}")
        self.reason = reason
        self.pos = pos


def flags_of(b):
    return {"refund": bool(b & 1), "member": bool(b & 2), "test": bool(b & 4), "resent": bool(b & 8)}


def parse_frame(data, pos=0):
    """data の pos バイト目から1フレームを読み、(フレームの辞書, 次の位置) を返す。"""
    if data[pos:pos + 2] != MAGIC:
        raise FrameError("magic", pos)
    if len(data) < pos + 6:
        raise FrameError("short", pos)
    vf, kind, n = HEAD.unpack_from(data, pos + 2)
    end = pos + 6 + n
    if len(data) < end + 4:
        raise FrameError("short", pos)
    (crc,) = struct.unpack_from("<I", data, end)
    if zlib.crc32(data[pos + 2:end]) != crc:
        raise FrameError("crc", pos)
    f = {"version": vf >> 4, "flags": flags_of(vf & 0x0F), "kind": kind}
    body = data[pos + 6:end]
    if kind == 1:
        t, store, reg, k = SALE.unpack_from(body, 0)
        if len(body) != SALE.size + 6 * k:
            raise FrameError("format", pos)
        items = []
        for i in range(k):
            off = SALE.size + 6 * i
            code, qty = ITEM.unpack_from(body, off)
            price = int.from_bytes(body[off + 3:off + 6], "big")
            items.append((code, qty, price))
        f.update(time=t, store=store, register=reg, items=items, amount=sum(q * p for _, q, p in items))
    elif kind == 2:
        if len(body) != CHECK.size:
            raise FrameError("format", pos)
        t, store, reg, st = CHECK.unpack_from(body, 0)
        f.update(time=t, store=store, register=reg, low_paper=bool(st & 1), drawer_open=bool(st & 2), battery=st >> 4)
    else:
        raise FrameError("format", pos)
    return f, end + 4


def read_log(data):
    """すき間なく並んだフレームを全部読む。読めないところは、次の目印まで飛ばす。(フレームのリスト, 飛ばした回数) を返す。"""
    frames, errors, pos = [], 0, 0
    while pos < len(data):
        try:
            f, pos = parse_frame(data, pos)
            frames.append(f)
        except FrameError:
            errors += 1
            nxt = data.find(MAGIC, pos + 1)
            if nxt < 0:
                break
            pos = nxt
    return frames, errors


def build_sale(time, store, register, items, flags=0):
    """売上のフレームのバイト列を作る。items は (商品コード, 数量, 単価) のリスト。"""
    body = SALE.pack(time, store, register, len(items))
    for code, qty, price in items:
        body += ITEM.pack(code, qty) + price.to_bytes(3, "big")
    head = HEAD.pack((2 << 4) | flags, 1, len(body)) + body
    return MAGIC + head + struct.pack("<I", zlib.crc32(head))


def summarize(frames):
    """テスト送信を除いた売上の集計：{"sales": 合計, "by_store": {店: 合計}, "items": {コード: 数量の合計}}。"""
    out = {"sales": 0, "by_store": {}, "items": {}}
    for f in frames:
        if f["kind"] != 1 or f["flags"]["test"]:
            continue
        out["sales"] += f["amount"]
        out["by_store"][f["store"]] = out["by_store"].get(f["store"], 0) + f["amount"]
        for code, qty, _ in f["items"]:
            out["items"][code] = out["items"].get(code, 0) + qty
    return out
