"""Cのプログラムを作って、何回か動かして測る道具（A01-COMP-001-H1 の模範解答）。"""

import statistics
import subprocess


def compile_c(src, exe, opt="-O1", extra=()):
    """cc でコンパイルする。失敗したら、エラーの文を付けて RuntimeError にする。"""
    r = subprocess.run(["cc", opt, *extra, "-o", str(exe), str(src)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"コンパイルに失敗しました：\n{r.stderr}")
    return exe


def run_once(exe, args=()):
    """1回動かし、出力の「名前 値」の行を {名前: 値} にする。"""
    r = subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True, check=True)
    out = {}
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2:
            try:
                out[parts[0]] = float(parts[1])
            except ValueError:
                pass
    return out


def measure(exe, args=(), repeats=5):
    """repeats 回動かし、名前ごとの中央値を返す。"""
    runs = [run_once(exe, args) for _ in range(repeats)]
    return {k: statistics.median(r[k] for r in runs) for k in runs[0]}
