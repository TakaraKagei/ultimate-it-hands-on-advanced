"""ページの置きかえを、まねて数える（A01-OS-002-H2 の模範解答）。"""

from collections import OrderedDict, deque


def simulate(refs, frames, policy="LRU"):
    """ページの番号の並び refs を、frames 枠のメモリで読んだときの、ページフォールトの回数を返す。

    policy："FIFO"（いちばん前に入れたものを追い出す）・"LRU"（いちばん長く使っていないもの）・
    "OPT"（いちばん先まで使わないもの。未来が分かる、くらべるための理想）
    """
    if frames <= 0:
        raise ValueError("frames は1以上")
    fault = 0
    if policy == "FIFO":
        mem = set()
        q = deque()
        for p in refs:
            if p not in mem:
                fault += 1
                if len(mem) == frames:
                    mem.discard(q.popleft())
                mem.add(p)
                q.append(p)
    elif policy == "LRU":
        mem = OrderedDict()
        for p in refs:
            if p in mem:
                mem.move_to_end(p)
            else:
                fault += 1
                if len(mem) == frames:
                    mem.popitem(last=False)
                mem[p] = True
    elif policy == "OPT":
        refs = list(refs)
        nxt = [0] * len(refs)
        last = {}
        for i in range(len(refs) - 1, -1, -1):
            nxt[i] = last.get(refs[i], float("inf"))
            last[refs[i]] = i
        mem = {}
        for i, p in enumerate(refs):
            if p not in mem:
                fault += 1
                if len(mem) == frames:
                    victim = max(mem, key=lambda q: mem[q])
                    del mem[victim]
            mem[p] = nxt[i]
    else:
        raise ValueError(f"知らない方法です：{policy}")
    return fault


def fault_curve(refs, max_frames, policy="LRU"):
    """frames を 1〜max_frames にしたときのフォールトの回数のリスト。"""
    refs = list(refs)
    return [simulate(refs, k, policy) for k in range(1, max_frames + 1)]
