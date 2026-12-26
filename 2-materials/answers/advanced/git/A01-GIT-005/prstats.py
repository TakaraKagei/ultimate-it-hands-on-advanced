"""大きなプルリクエストの差分を分類して、本当に読むべき行を数える（A01-GIT-005-H1 の模範解答）。"""

import ast
import subprocess
from dataclasses import dataclass
from pathlib import PurePosixPath


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return r.stdout


@dataclass
class FileChange:
    path: str            # 新しい場所（消したファイルは古い場所）
    old_path: str        # 古い場所（足したファイルは None）
    status: str          # A・D・M・R
    kind: str            # rename・generated・format・docs・test・code
    added: int
    deleted: int


def _blob(repo, rev, path):
    return git(repo, "rev-parse", f"{rev}:{path}").strip()


def _lines(repo, blob):
    return len(git(repo, "cat-file", "blob", blob).splitlines())


def _numstat(repo, a, b, *flags):
    out = git(repo, "diff", "--numstat", *flags, a, b).split()
    return (0, 0) if not out or out[0] == "-" else (int(out[0]), int(out[1]))


def _generated(repo, rev, path):
    out = git(repo, "check-attr", f"--source={rev}", "linguist-generated", "--", path)
    return out.strip().endswith(": true")


def _same_python(repo, path, old_blob, new_blob):
    """.py なら、字下げの変化で意味が変わっていないか（構文の木が同じか）。ほかのファイルは True。"""
    if path.suffix != ".py":
        return True
    try:
        trees = [ast.dump(ast.parse(git(repo, "cat-file", "blob", b))) for b in (old_blob, new_blob)]
    except SyntaxError:
        return False
    return trees[0] == trees[1]


def entries(repo, base, head):
    """[(状態, 古い場所, 新しい場所)]。名前の変更も見つける。"""
    out = []
    for line in git(repo, "diff", "-M", "--name-status", base, head).splitlines():
        parts = line.split("\t")
        st = parts[0][0]
        if st == "R":
            out.append(("R", parts[1], parts[2]))
        elif st == "A":
            out.append(("A", None, parts[1]))
        elif st == "D":
            out.append(("D", parts[1], parts[1]))
        else:
            out.append(("M", parts[1], parts[1]))
    return out


def classify(repo, base, head, status, old, new):
    old_b = _blob(repo, base, old) if old else None
    new_b = _blob(repo, head, new) if status != "D" else None
    if old_b and new_b:
        added, deleted = _numstat(repo, old_b, new_b)
    else:
        added, deleted = (_lines(repo, new_b), 0) if new_b else (0, _lines(repo, old_b))
    p = PurePosixPath(new)
    if status == "R" and old_b == new_b:
        kind = "rename"
    elif _generated(repo, head if new_b else base, new):
        kind = "generated"
    elif old_b and new_b and _numstat(repo, old_b, new_b, "-w", "--ignore-blank-lines") == (0, 0) \
            and _same_python(repo, p, old_b, new_b):
        kind = "format"
    elif p.suffix in (".md", ".txt", ".rst"):
        kind = "docs"
    elif p.parts[0] == "tests" or p.name.startswith("test_"):
        kind = "test"
    else:
        kind = "code"
    return FileChange(new, old, status, kind, added, deleted)


def analyze(repo, base, head):
    return sorted((classify(repo, base, head, *e) for e in entries(repo, base, head)), key=lambda c: c.path)


def summary(changes):
    by = {}
    for c in changes:
        k = by.setdefault(c.kind, {"files": 0, "lines": 0})
        k["files"] += 1
        k["lines"] += c.added + c.deleted
    total = sum(v["lines"] for v in by.values())
    review = sum(by.get(k, {"lines": 0})["lines"] for k in ("code", "test"))
    return {"files": len(changes), "total": total, "by_kind": dict(sorted(by.items())), "review_lines": review}


def _signatures(src):
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            out[node.name] = f"{node.name}({ast.unparse(node.args)})"
    return out


def api_changes(repo, base, head, changes):
    """外から呼ばれる関数（先頭が _ でない、いちばん外の関数）で、形が変わったか消えたもの。

    [(パス, 関数の名前, 前の形, 後の形 か None)] をパス・名前の順に。
    """
    out = []
    for c in changes:
        if c.kind != "code" or not c.path.endswith(".py") or c.status == "A":
            continue
        before = _signatures(git(repo, "show", f"{base}:{c.old_path}"))
        after = {} if c.status == "D" else _signatures(git(repo, "show", f"{head}:{c.path}"))
        for name, sig in before.items():
            if after.get(name) != sig:
                out.append((c.path, name, sig, after.get(name)))
    return sorted(out)
