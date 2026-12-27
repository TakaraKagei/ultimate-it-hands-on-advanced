"""A01-WEB-008-H2 模範解答：E2E テストの考え方（役割で探す・待つ・キーボードの順）を作る。"""

import time


def get_by_role(items, role, name):
    """items は (役割, 名前, …) のリスト。ちょうど 1 つ見つかればそれを返す。
    0 個なら LookupError、2 個以上なら ValueError（どれを押すか決められない）。"""
    hits = [it for it in items if it[0] == role and it[1] == name]
    if not hits:
        raise LookupError(f"{role} 「{name}」が見つかりません")
    if len(hits) > 1:
        raise ValueError(f"{role} 「{name}」が {len(hits)} 個あります")
    return hits[0]


def wait_for(fn, timeout=5.0, interval=0.05):
    """fn() が真の値を返すまで、interval ごとに試す。timeout を過ぎたら TimeoutError。"""
    end = time.monotonic() + timeout
    while True:
        try:
            v = fn()
        except (LookupError, ValueError):
            v = None
        if v:
            return v
        if time.monotonic() >= end:
            raise TimeoutError(f"{timeout} 秒待っても、そうなりませんでした")
        time.sleep(interval)


def simulate(delays, strategy, sleep=0.5, timeout=5.0):
    """画面の準備にかかる秒（delays）に対して、何回成功するか。
    'sleep' は決めた秒だけ待ってから 1 回だけ探す。'wait' は timeout まで探し続ける。"""
    limit = sleep if strategy == "sleep" else timeout
    return sum(1 for d in delays if d <= limit)


FOCUSABLE = {"a", "button", "input", "select", "textarea"}


def tab_order(elements):
    """Tab キーで移る順。elements は {'tag', 'attrs', 'name'} の辞書のリスト（文書の順）。
    正の tabindex を小さい順に先に、そのあと 0 と、ふつうに選べる要素を文書の順に。-1 は入らない。"""
    pos, normal = [], []
    for i, e in enumerate(elements):
        a = e.get("attrs", {})
        if "disabled" in a or (e["tag"] == "input" and a.get("type") == "hidden"):
            continue
        if e["tag"] == "a" and "href" not in a and "tabindex" not in a:
            continue
        ti = a.get("tabindex")
        if ti is not None and ti.lstrip("-").isdigit():
            t = int(ti)
            if t < 0:
                continue
            (pos if t > 0 else normal).append((t, i, e["name"]))
        elif e["tag"] in FOCUSABLE:
            normal.append((0, i, e["name"]))
    return [n for _, _, n in sorted(pos)] + [n for _, _, n in normal]
