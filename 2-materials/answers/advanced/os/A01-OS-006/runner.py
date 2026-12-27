"""A01-OS-006-H2 模範解答：シェルの道具を Python から安全に使い、危ない一行の命令を見つける。"""

import re
import shlex
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def find_files(root, suffix=".jsonl"):
    """root の下の、suffix で終わるファイルを名前の順に（空白やかっこが入っていてもよい）。"""
    return sorted(p for p in Path(root).rglob(f"*{suffix}") if p.is_file())


def jq_lines(filter_, paths):
    """jq を、シェルを通さずに動かす。壊れた行は飛ばす（fromjson?）。出力の行のリスト。"""
    if shutil.which("jq") is None:
        raise FileNotFoundError("jq が見つかりません")
    cmd = ["jq", "-R", "-r", f"fromjson? | {filter_}", *map(str, paths)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return res.stdout.splitlines()


def parallel_map(fn, items, workers=4):
    """fn を items のそれぞれに、同時に workers 個まで動かす。結果は items の順。"""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, items))


def shell_quote(args):
    """人に見せる・シェルに貼るための、安全に引用した一行。"""
    return shlex.join(str(a) for a in args)


RULES = [
    ("ls-loop", re.compile(r"for\s+\w+\s+in\s+\$\((ls|find)\b")),
    ("xargs-no-null", re.compile(r"\|\s*xargs(?![^|]*\s-0)")),
    ("grep-json", re.compile(r"grep[^|]*['\"][^'\"]*\\?\"\w+\\?\":")),
    ("jq-strict", re.compile(r"\bjq\b(?![^|]*fromjson\?)(?![^|]*\s-R)")),
    ("unquoted-var", re.compile(r"\b(rm|mv|cp|cat)\b[^|;]*\s\$\w+")),
]


def audit(script):
    """(行の番号, コード) のリスト。# で始まる行は飛ばす。"""
    out = []
    for no, line in enumerate(script.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        for code, pat in RULES:
            if pat.search(s):
                out.append((no, code))
    return out
