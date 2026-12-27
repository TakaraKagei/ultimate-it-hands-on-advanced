"""A01-AIDEV-005-H2 模範解答：係の主張を、元のファイルで確かめる。"""

from pathlib import Path


def verify(claim, root):
    """("ok", 行番号) か ("wrong-line", 本当の行番号) か ("not-found", None)。"""
    path = Path(root) / claim["file"]
    if not path.is_file() or Path(claim["file"]).name != claim["file"]:
        return "not-found", None
    lines = path.read_text(encoding="utf-8").splitlines()
    want = claim["text"]

    def has(i):
        return 1 <= i <= len(lines) and lines[i - 1].endswith(" " + want) and lines[i - 1].startswith(claim["time"])
    if has(claim["line"]):
        return "ok", claim["line"]
    for i in range(1, len(lines) + 1):
        if has(i):
            return "wrong-line", i
    return "not-found", None


def crosscheck(claims, root):
    """(採用した主張のリスト, 却下した主張のリスト)。行番号のずれは直して採用し、ないものは理由を付けて却下する。"""
    ok, bad = [], []
    for c in claims:
        status, line = verify(c, root)
        if status == "ok":
            ok.append(c)
        elif status == "wrong-line":
            ok.append({**c, "line": line, "fixed_from": c["line"]})
        else:
            bad.append({**c, "reason": "ファイルにない"})
    return ok, bad


def timeline(claims, since=None):
    """ERROR の主張を時刻の順に並べる（同じ時刻はファイル名の順）。since があれば、その時刻より前は除く。"""
    errs = [c for c in claims if c["level"] == "ERROR" and (since is None or c["time"] >= since)]
    return sorted(errs, key=lambda c: (c["time"], c["file"], c["line"]))


def redo_ids(tasks, rejected):
    """却下した主張のファイルを受け持っていた仕事の id（仕事の順）。作り話をした係の仕事は、別の係にやり直させる。"""
    files = {c["file"] for c in rejected}
    return [t["id"] for t in tasks if files & set(t["files"])]
