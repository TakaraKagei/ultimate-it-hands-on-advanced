"""A01-DEVOPS-001-H1 の模範解答：nginx の split_clients と同じ振り分けを、自分で計算する。"""

M = 0x5BD1E995
MASK = 0xFFFFFFFF


def murmur2(data: bytes) -> int:
    """nginx の ngx_murmur_hash2 と同じ 32 ビットのハッシュ（種は 0、長さを最初に混ぜる）。"""
    h = len(data) & MASK
    i, n = 0, len(data)
    while n >= 4:
        k = data[i] | data[i + 1] << 8 | data[i + 2] << 16 | data[i + 3] << 24
        k = (k * M) & MASK
        k ^= k >> 24
        k = (k * M) & MASK
        h = (h * M) & MASK
        h ^= k
        i += 4
        n -= 4
    if n == 3:
        h ^= data[i + 2] << 16
    if n >= 2:
        h ^= data[i + 1] << 8
    if n >= 1:
        h ^= data[i]
        h = (h * M) & MASK
    h ^= h >> 13
    h = (h * M) & MASK
    h ^= h >> 15
    return h


def boundaries(splits):
    """splits は [(割合 % か None, 名前)]（None は残り全部 "*"）。[(この値より小さいハッシュ, 名前)]。
    割合は累計し、上限は 累計 × 0xffffffff / 100 の切り捨て。"""
    out, total = [], 0.0
    for pct, name in splits:
        if pct is None:
            out.append((MASK + 1, name))
        else:
            total += pct
            out.append((int(round(total * 100) * MASK // 10000), name))
    return out


def pool(user, splits):
    """そのお客さんが振り分けられる先（どこにも入らなければ None）。"""
    h = murmur2(user.encode())
    for top, name in boundaries(splits):
        if h < top:
            return name
    return None


def share(users, splits, name):
    """users のうち name に入る割合（小数 4 けた）。"""
    return round(sum(pool(u, splits) == name for u in users) / len(users), 4)


def moved(users, before, after, name="green"):
    """割合を before から after に変えたとき {"in": 新しく name に入った人数, "out": name から出た人数}。"""
    a = {u for u in users if pool(u, before) == name}
    b = {u for u in users if pool(u, after) == name}
    return {"in": len(b - a), "out": len(a - b)}


def expected_failures(plan, rps, error_rate, stop_after=None):
    """plan は [(新しい版の割合 %, 秒)]。stop_after 段目（1 から）で止めて戻すなら、そこまで。
    新しい版の要求のうち error_rate が失敗するときの、失敗の数の見込み（小数 1 けた）。"""
    steps = plan if stop_after is None else plan[:stop_after]
    return round(sum(rps * sec * pct / 100 * error_rate for pct, sec in steps), 1)
