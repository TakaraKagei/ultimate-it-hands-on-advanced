"""落ちても壊れない保存（A01-OS-003-H1 の模範解答）。"""

import json
import os
from pathlib import Path


def atomic_write(path, data, fsync=os.fsync):
    """data（bytes）を path に保存する。途中で落ちても、path は「前の中身」か「新しい中身」のどちらか。

    同じフォルダに一時ファイルを作って書き、fsync してから os.replace で入れかえ、フォルダも fsync する。
    """
    path = Path(path)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        view = memoryview(data)
        while view:
            n = os.write(fd, view)
            view = view[n:]
        fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    dfd = os.open(path.parent, os.O_RDONLY)
    try:
        fsync(dfd)
    finally:
        os.close(dfd)


def append_record(path, record, fsync=os.fsync):
    """record（辞書）を JSON の1行にして、path の最後に足し、fsync する。"""
    line = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(fd, line)
        fsync(fd)
    finally:
        os.close(fd)


def read_records(path):
    """JSON Lines を読む。最後の行が途中で切れていたら（改行で終わっていない・読めない）、その行は捨てる。

    (記録のリスト, 捨てた行の数) を返す。ファイルがなければ ([], 0)。
    """
    p = Path(path)
    if not p.exists():
        return [], 0
    raw = p.read_bytes()
    lines = raw.split(b"\n")
    tail = lines.pop()              # 改行で終わっていれば b""
    out, dropped = [], 0
    for ln in lines:
        if not ln:
            continue
        out.append(json.loads(ln))
    if tail:
        dropped = 1
    return out, dropped
