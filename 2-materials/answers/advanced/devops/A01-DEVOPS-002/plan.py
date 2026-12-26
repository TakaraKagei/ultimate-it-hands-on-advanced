"""A01-DEVOPS-002-H1 の模範解答：ワークフローの YAML を読み、ジョブの数・かかる時間・値段・動くかどうかを計算する。"""

import itertools
import re

import yaml


def load(path):
    """YAML を読む。PyYAML は `on:` を True（真偽値）と読むので、"on" に直す。"""
    wf = yaml.safe_load(open(path, encoding="utf-8"))
    if True in wf:
        wf["on"] = wf.pop(True)
    return wf


def events(wf):
    """動くきっかけの名前の一覧（並びは書いた順）。"""
    on = wf["on"]
    if isinstance(on, str):
        return [on]
    if isinstance(on, list):
        return list(on)
    return list(on)


def expand(matrix):
    """matrix を組み合わせの一覧に。exclude で消してから、include を足す。
    include の各項目は、元の値を書きかえずに足せる組み合わせすべてに足す。どこにも足せなければ、新しい組み合わせにする。"""
    if not matrix:
        return [{}]
    keys = [k for k in matrix if k not in ("include", "exclude")]
    combos = [dict(zip(keys, vals)) for vals in itertools.product(*[matrix[k] for k in keys])] if keys else []
    for ex in matrix.get("exclude", []):
        combos = [c for c in combos if not all(c.get(k) == v for k, v in ex.items())]
    for inc in matrix.get("include", []):
        added = False
        for c in combos:
            if all(c[k] == v for k, v in inc.items() if k in keys):
                c.update({k: v for k, v in inc.items() if k not in keys})
                added = True
        if not added:
            combos.append(dict(inc))
    return combos


def needs_of(job):
    n = job.get("needs", [])
    return [n] if isinstance(n, str) else list(n)


def instances(wf):
    """{ジョブ名: [組み合わせ]}（matrix がないジョブは [{}]）。"""
    return {name: expand(job.get("strategy", {}).get("matrix")) for name, job in wf["jobs"].items()}


def schedule(wf, seconds):
    """seconds(ジョブ名, 組み合わせ) → 秒。ランナーは何台でも同時に使えるとする。
    ジョブは needs が全部終わってから始まり、組み合わせは同時に動く。
    {"finish": {ジョブ: 終わる秒}, "wall": 全体の秒, "path": いちばん長い道のジョブ名の並び}（秒は小数 2 けた）"""
    inst = instances(wf)
    finish, prev = {}, {}

    def f(name):
        if name not in finish:
            start, before = 0.0, None
            for n in needs_of(wf["jobs"][name]):
                if f(n) > start:
                    start, before = f(n), n
            finish[name] = start + max(seconds(name, c) for c in inst[name])
            prev[name] = before
        return finish[name]

    for name in wf["jobs"]:
        f(name)
    last = max(finish, key=finish.get)
    path = []
    while last:
        path.append(last)
        last = prev[last]
    return {"finish": {k: round(v, 2) for k, v in finish.items()}, "wall": round(max(finish.values()), 2), "path": path[::-1]}


def billed_usd(runs, prices):
    """runs は [(ランナーの種類, 秒)]。1 分あたりの値段で足した米ドル（小数 4 けた）。"""
    return round(sum(sec / 60 * prices[os] for os, sec in runs), 4)


def glob_re(pattern):
    """GitHub の paths の書き方を正規表現に。`**/` は 0 個以上のフォルダ、`**` は何でも、`*` と `?` は / を含まない。"""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def included(patterns, path):
    """上から順に見て、最後に当てはまった書き方で決める（! は外す）。どれにも当てはまらなければ False。"""
    res = False
    for p in patterns:
        neg = p.startswith("!")
        if glob_re(p[1:] if neg else p).match(path):
            res = not neg
    return res


def runs(wf, event, branch, changed):
    """その出来事・ブランチ・変わったファイルで、このワークフローが動くか。branches・paths・paths-ignore を見る。"""
    on = wf["on"]
    if event not in events(wf):
        return False
    cfg = on.get(event) if isinstance(on, dict) else None
    cfg = cfg or {}
    if "branches" in cfg and not included(cfg["branches"], branch):
        return False
    if "paths" in cfg and not any(included(cfg["paths"], f) for f in changed):
        return False
    if "paths-ignore" in cfg and all(included(cfg["paths-ignore"], f) for f in changed):
        return False
    return True
