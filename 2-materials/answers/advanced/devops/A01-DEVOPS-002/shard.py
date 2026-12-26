"""A01-DEVOPS-002-H2 の模範解答：テストを分ける・キャッシュのキーと復元・必須のチェック。"""

import hashlib


def naive(files, n):
    """名前の順に並べ、前から同じ数ずつ n 個に分ける（余りは後ろの組へ 1 つずつ）。"""
    files = sorted(files)
    k, r = divmod(len(files), n)
    out, i = [], 0
    for s in range(n):
        size = k + (1 if s >= n - r else 0)
        out.append(files[i:i + size])
        i += size
    return out


def lpt(timings, n):
    """長いものから順に、今いちばん合計が少ない組へ入れる（同じなら番号の小さい組。同じ長さなら名前の順）。"""
    shards, load = [[] for _ in range(n)], [0.0] * n
    for f in sorted(timings, key=lambda f: (-timings[f], f)):
        i = load.index(min(load))
        shards[i].append(f)
        load[i] += timings[f]
    return shards


def makespan(shards, timings):
    """いちばん長い組の合計（小数 2 けた）。"""
    return round(max(sum(timings[f] for f in s) for s in shards), 2)


def cache_key(prefix, *contents):
    """prefix + 中身（バイト列）を順につないだ SHA-256 の先頭 16 文字。"""
    h = hashlib.sha256()
    for c in contents:
        h.update(c)
    return prefix + h.hexdigest()[:16]


def restore(key, restore_keys, caches, branch, default="main"):
    """caches は [{"key", "created", "branch"}]。使えるのは、今のブランチか、既定のブランチで作ったものだけ。
    key と同じものがあればそれ（今のブランチを優先）。なければ restore_keys を順に、前方一致でいちばん新しいもの。なければ None。"""
    usable = [c for c in caches if c["branch"] in (branch, default)]
    exact = [c for c in usable if c["key"] == key]
    if exact:
        return sorted(exact, key=lambda c: (c["branch"] != branch, -c["created"]))[0]["key"]
    for rk in restore_keys:
        hit = [c for c in usable if c["key"].startswith(rk)]
        if hit:
            return max(hit, key=lambda c: c["created"])["key"]
    return None


def pending(required, reported):
    """必須のチェックのうち、結果が来ないもの（「Pending」のまま残り、マージできない）。"""
    return [r for r in required if r not in reported]
