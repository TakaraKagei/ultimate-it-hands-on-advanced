"""strace の出力を読んで、まとめる（A01-OS-001-H1 の模範解答）。

`strace -f -T -o trace.txt コマンド` の出力の1行は、たとえば次のような形：

    1234  openat(AT_FDCWD, "/etc/hostname", O_RDONLY|O_CLOEXEC) = 3 <0.000019>
    1234  openat(AT_FDCWD, "/x", O_RDONLY) = -1 ENOENT (No such file or directory) <0.000011>
"""

import re

LINE = re.compile(
    r"^(?:(?P<pid>\d+)\s+)?(?P<name>[a-z_][a-z0-9_]*)\((?P<args>.*)\)\s+=\s+"
    r"(?P<ret>-?\d+|0x[0-9a-f]+|\?)(?:\s+(?P<err>E[A-Z]+)\b[^<]*)?(?:\s*<(?P<dur>[\d.]+)>)?\s*$"
)


def parse_line(line):
    """1行を読み、辞書を返す。システムコールの行でなければ None。

    辞書：pid（int か None）・name・args（括弧の中の文字列）・ret（int。"?" なら None）・
    err（"ENOENT" などか None）・dur（秒の float か None）
    """
    m = LINE.match(line.strip())
    if not m:
        return None
    ret = m["ret"]
    if ret == "?":
        val = None
    elif ret.startswith("0x"):
        val = int(ret, 16)
    else:
        val = int(ret)
    return {"pid": int(m["pid"]) if m["pid"] else None, "name": m["name"], "args": m["args"], "ret": val,
            "err": m["err"], "dur": float(m["dur"]) if m["dur"] else None}


def summarize(lines):
    """行のリストから、{名前: {"count": 回数, "errors": 失敗の回数, "time": 時間の合計（秒）}} を返す。"""
    out = {}
    for line in lines:
        r = parse_line(line)
        if r is None:
            continue
        s = out.setdefault(r["name"], {"count": 0, "errors": 0, "time": 0.0})
        s["count"] += 1
        if r["err"]:
            s["errors"] += 1
        if r["dur"]:
            s["time"] += r["dur"]
    return out


def opened_files(lines):
    """open・openat で開こうとしたファイルを、(パス, 成功したか) のリストにして、順番に返す。"""
    out = []
    for line in lines:
        r = parse_line(line)
        if r is None or r["name"] not in ("open", "openat"):
            continue
        m = re.search(r'"((?:[^"\\]|\\.)*)"', r["args"])
        if m:
            out.append((m.group(1), r["err"] is None))
    return out
