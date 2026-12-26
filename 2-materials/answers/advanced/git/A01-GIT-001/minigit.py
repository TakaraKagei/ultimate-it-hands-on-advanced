"""Git のオブジェクトと参照を自分で書く・読む（A01-GIT-001-H1・H2 の模範解答）。"""

import hashlib
import os
import stat
import zlib
from pathlib import Path


# ---------------------------------------------------------------- H1 書く
def object_id(kind, data, algo="sha1"):
    """「種類 大きさ\\0」を前につけた中身のハッシュ（16進）。"""
    return hashlib.new(algo, f"{kind} {len(data)}\0".encode() + data).hexdigest()


def init(repo):
    g = Path(repo) / ".git"
    (g / "objects").mkdir(parents=True, exist_ok=True)
    (g / "refs" / "heads").mkdir(parents=True, exist_ok=True)
    (g / "refs" / "tags").mkdir(parents=True, exist_ok=True)
    if not (g / "HEAD").exists():
        (g / "HEAD").write_text("ref: refs/heads/main\n")
    return g


def _obj_path(repo, oid):
    return Path(repo) / ".git" / "objects" / oid[:2] / oid[2:]


def write_object(repo, kind, data):
    oid = object_id(kind, data)
    p = _obj_path(repo, oid)
    if not p.exists():                     # 同じ中身はもうある（書かない）
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(zlib.compress(f"{kind} {len(data)}\0".encode() + data))
        os.replace(tmp, p)
    return oid


def read_object(repo, oid):
    raw = zlib.decompress(_obj_path(repo, oid).read_bytes())
    header, _, data = raw.partition(b"\0")
    kind, size = header.decode().split(" ")
    if int(size) != len(data):
        raise ValueError(f"{oid} の大きさが合わない")
    return kind, data


def write_tree(repo, folder, ignore=(".git",)):
    """folder をツリーのオブジェクトにする。空のフォルダは入れない（ファイルが1つもないフォルダは None）。"""
    entries = []
    for p in Path(folder).iterdir():
        if p.name in ignore:
            continue
        if p.is_dir():
            sub = write_tree(repo, p, ignore)
            if sub:
                entries.append(("40000", p.name, sub))
        elif p.is_file():
            mode = "100755" if p.stat().st_mode & stat.S_IXUSR else "100644"
            entries.append((mode, p.name, write_object(repo, "blob", p.read_bytes())))
    if not entries:
        return None
    # 並べ方：フォルダは名前の後ろに "/" があるものとして比べる
    entries.sort(key=lambda e: e[1].encode() + (b"/" if e[0] == "40000" else b""))
    data = b"".join(f"{m} {n}".encode() + b"\0" + bytes.fromhex(o) for m, n, o in entries)
    return write_object(repo, "tree", data)


def commit(repo, tree, parents, message, author="Komorebi <dev@example.com>", when=(1798178400, "+0900")):
    ts, tz = when
    lines = [f"tree {tree}"] + [f"parent {p}" for p in parents]
    lines += [f"author {author} {ts} {tz}", f"committer {author} {ts} {tz}", "", message]
    return write_object(repo, "commit", ("\n".join(lines) + "\n").encode())


def update_ref(repo, ref, oid):
    p = Path(repo) / ".git" / ref
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(oid + "\n")


def head_commit(repo):
    """HEAD がさすコミット（まだなければ None）。"""
    head = (Path(repo) / ".git" / "HEAD").read_text().strip()
    if not head.startswith("ref: "):
        return head                         # 切りはなされた HEAD
    p = Path(repo) / ".git" / head[5:]
    return p.read_text().strip() if p.exists() else None


# ---------------------------------------------------------------- H2 読む
def parse_commit(data):
    head, _, msg = data.decode().partition("\n\n")
    out = {"tree": None, "parents": [], "author": None, "committer": None, "message": msg.rstrip("\n")}
    for line in head.splitlines():
        k, _, v = line.partition(" ")
        if k == "parent":
            out["parents"].append(v)
        elif k in out:
            out[k] = v
    return out


def ls_tree(repo, oid):
    kind, data = read_object(repo, oid)
    if kind != "tree":
        raise ValueError(f"{oid} は tree ではない（{kind}）")
    out, i = [], 0
    while i < len(data):
        sp = data.index(b" ", i)
        nul = data.index(b"\0", sp)
        mode, name = data[i:sp].decode(), data[sp + 1:nul].decode()
        sha = data[nul + 1:nul + 21].hex()
        out.append((mode, "tree" if mode == "40000" else "blob", sha, name))
        i = nul + 21
    return out


def walk(repo, tree, prefix=""):
    """ツリーの中のすべてのファイル：{パス: (mode, blob)}。"""
    out = {}
    for mode, kind, sha, name in ls_tree(repo, tree):
        path = prefix + name
        if kind == "tree":
            out.update(walk(repo, sha, path + "/"))
        else:
            out[path] = (mode, sha)
    return out


def log(repo, start):
    """最初の親だけをたどったコミットの列（新しい順）。"""
    out, c = [], start
    while c:
        out.append(c)
        ps = parse_commit(read_object(repo, c)[1])["parents"]
        c = ps[0] if ps else None
    return out


def _tree_of(repo, c):
    kind, data = read_object(repo, c)
    return parse_commit(data)["tree"] if kind == "commit" else c


def diff_trees(repo, a, b):
    """a から b への変化：[(A|D|M, パス)] をパスの順に。コミットを渡してもよい。"""
    x, y = walk(repo, _tree_of(repo, a)), walk(repo, _tree_of(repo, b))
    out = []
    for p in sorted(set(x) | set(y)):
        if p not in x:
            out.append(("A", p))
        elif p not in y:
            out.append(("D", p))
        elif x[p] != y[p]:
            out.append(("M", p))
    return out


def ancestors(repo, c):
    seen, todo = set(), [c]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo += parse_commit(read_object(repo, n)[1])["parents"]
    return seen


def merge_base(repo, a, b):
    """共通の祖先のうち、ほかの共通の祖先の祖先でないもの（いちばん近いもの）。名前順のリスト。"""
    common = ancestors(repo, a) & ancestors(repo, b)
    best = {c for c in common if not any(c != d and c in ancestors(repo, d) for d in common)}
    return sorted(best)
