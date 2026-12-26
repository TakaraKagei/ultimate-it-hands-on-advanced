"""履歴を書きかえて、ファイルや文字列を取り除く（A01-GIT-002-H2 の模範解答）。"""

import subprocess


def git(repo, *args, data=None):
    r = subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode())
    return r.stdout


def _entries(repo, tree):
    out = git(repo, "ls-tree", "-z", tree).decode()
    for e in filter(None, out.split("\0")):
        meta, name = e.split("\t", 1)
        mode, kind, oid = meta.split()
        yield mode, kind, oid, name


def rewrite(repo, drop_paths=(), replace=None, refs=None):
    """refs（省略すると refs/heads と refs/tags の全部）の履歴を書きかえる。{古いコミット: 新しいコミット} を返す。

    drop_paths のファイルを消し、すべてのブロブの中の replace のキー（bytes）を値に置きかえる。
    作者・コミットした人・時刻・メッセージはそのまま残す。中身が変わらないコミットは同じ ID のまま。
    """
    drop, replace = set(drop_paths), replace or {}
    if refs is None:
        refs = git(repo, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/tags").decode().split()
    blob_map, tree_map, commit_map = {}, {}, {}

    def new_blob(oid):
        if oid not in blob_map:
            data = git(repo, "cat-file", "blob", oid)
            new = data
            for a, b in replace.items():
                new = new.replace(a, b)
            blob_map[oid] = oid if new == data else git(repo, "hash-object", "-w", "--stdin", data=new).decode().strip()
        return blob_map[oid]

    def new_tree(oid, prefix):
        key = (oid, prefix)
        if key not in tree_map:
            lines = []
            for mode, kind, sub, name in _entries(repo, oid):
                path = prefix + name
                if path in drop:
                    continue
                if kind == "tree":
                    sub = new_tree(sub, path + "/")
                    if sub is None:
                        continue
                elif kind == "blob":
                    sub = new_blob(sub)
                lines.append(f"{mode} {kind} {sub}\t{name}")
            if not lines and prefix:
                tree_map[key] = None             # 空になったフォルダは消える
            else:
                tree_map[key] = git(repo, "mktree", "-z", data="".join(x + "\0" for x in lines).encode()).decode().strip()
        return tree_map[key]

    tips = {ref: git(repo, "rev-parse", ref).decode().strip() for ref in refs}
    commits = git(repo, "rev-list", "--topo-order", "--reverse", *[f"{r}^{{commit}}" for r in refs]).decode().split()
    for c in commits:
        raw = git(repo, "cat-file", "commit", c)
        head, sep, msg = raw.partition(b"\n\n")
        lines = []
        for line in head.split(b"\n"):
            if line.startswith(b"tree "):
                line = b"tree " + new_tree(line[5:].decode(), "").encode()
            elif line.startswith(b"parent "):
                line = b"parent " + commit_map[line[7:].decode()].encode()
            lines.append(line)
        new = b"\n".join(lines) + sep + msg
        commit_map[c] = c if new == raw else git(repo, "hash-object", "-t", "commit", "-w", "--stdin", data=new).decode().strip()

    for ref, old in tips.items():
        kind = git(repo, "cat-file", "-t", old).decode().strip()
        if kind == "commit":
            new = commit_map[old]
        else:                                    # 注釈付きタグ：指す先を書きかえたタグを作る
            raw = git(repo, "cat-file", "tag", old)
            first, rest = raw.split(b"\n", 1)
            target = first[7:].decode()
            new_raw = b"object " + commit_map.get(target, target).encode() + b"\n" + rest
            new = old if new_raw == raw else git(repo, "hash-object", "-t", "tag", "-w", "--stdin", data=new_raw).decode().strip()
        if new != old:
            git(repo, "update-ref", ref, new, old)
    return commit_map


def forget(repo):
    """手元から、古いものを今すぐ消す：索引を今の HEAD にそろえ、reflog を期限切れにして、届かないオブジェクトを消す。

    索引（git add の置き場）も古いブロブを指しているので、そのままだと gc で消えない。作業フォルダのファイルは消さない。
    """
    if git(repo, "rev-parse", "--is-bare-repository").strip() == b"false":
        git(repo, "read-tree", "HEAD")
    for ref in git(repo, "for-each-ref", "--format=%(refname)", "refs/original").decode().split():
        git(repo, "update-ref", "-d", ref)
    git(repo, "reflog", "expire", "--expire=now", "--expire-unreachable=now", "--all")
    git(repo, "gc", "-q", "--prune=now")
