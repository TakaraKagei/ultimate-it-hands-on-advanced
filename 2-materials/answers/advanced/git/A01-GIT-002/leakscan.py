"""リポジトリの中の秘密を、すべてのオブジェクトから探す（A01-GIT-002-H1 の模範解答）。"""

import math
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field

PATTERNS = [
    ("kmr_key", re.compile(r"kmr_(?:live|test)_[0-9a-f]{32}")),
    ("private_key", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
]
ASSIGN = re.compile(r"""(?i)(?:password|passwd|secret|api_key|token)\w*\s*[:=]\s*["']([^"'\s]{12,})["']""")
MIN_ENTROPY = 3.0


def entropy(s):
    """1文字あたりのシャノンのエントロピー（ビット）。"""
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def find_secrets(text):
    """[(行番号, 種類, 見つけた文字列)] を行の順に。"""
    out = []
    for no, line in enumerate(text.splitlines(), 1):
        for kind, pat in PATTERNS:
            out += [(no, kind, m.group(0)) for m in pat.finditer(line)]
        for m in ASSIGN.finditer(line):
            if entropy(m.group(1)) >= MIN_ENTROPY and not any(p.search(m.group(1)) for _, p in PATTERNS):
                out.append((no, "assignment", m.group(1)))
    return out


def git(repo, *args, data=None):
    r = subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode())
    return r.stdout


def objects(repo):
    """{ID: 種類} ― どこからも指されていないものも含めて、すべて。"""
    out = git(repo, "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)").decode()
    return dict(line.split() for line in out.splitlines())


def _files(repo, commit, cache):
    if commit not in cache:
        out = git(repo, "ls-tree", "-r", "-z", commit).decode()
        cache[commit] = [(e.split()[2], e.split("\t", 1)[1]) for e in out.split("\0") if e]
    return cache[commit]


def where(repo, blob, _cache=None):
    """blob を含むコミットと場所：([(参照の名前, パス)], {コミット})。reflog だけから届くものは "reflog"。"""
    cache = _cache if _cache is not None else {}
    places, commits, seen = set(), set(), set()
    refs = git(repo, "for-each-ref", "--format=%(refname)").decode().split()
    for ref in refs:
        for c in git(repo, "rev-list", ref).decode().split():
            seen.add(c)
            for b, path in _files(repo, c, cache):
                if b == blob:
                    places.add((ref, path))
                    commits.add(c)
    try:
        reflog = git(repo, "rev-list", "--reflog").decode().split()
    except RuntimeError:
        reflog = []
    for c in reflog:
        if c not in seen:
            for b, path in _files(repo, c, cache):
                if b == blob:
                    places.add(("reflog", path))
                    commits.add(c)
    return sorted(places), commits


@dataclass
class Finding:
    blob: str
    line: int
    kind: str
    value: str
    places: list = field(default_factory=list)    # [] なら、どこからも届かない（でも、まだある）
    commits: set = field(default_factory=set)


def scan_repo(repo):
    """すべてのブロブを調べる。ブロブ・行の順。"""
    cache, out = {}, []
    for oid, kind in sorted(objects(repo).items()):
        if kind != "blob":
            continue
        text = git(repo, "cat-file", "blob", oid).decode(errors="replace")
        hits = find_secrets(text)
        if hits:
            places, commits = where(repo, oid, cache)
            out += [Finding(oid, no, k, v, places, commits) for no, k, v in hits]
    return out
