"""git bisect run から呼ぶ、速さの判定（A01-GIT-003-H2 の模範解答）。

    git bisect run python <このファイル> [--repeat 5] [--threshold 0.005] [--stat min]

終了コード：0 = 良い（速い）、1 = 悪い（遅い）、125 = 調べられない（読みこめない）。
"""

import argparse
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import bench  # noqa: E402


def measure(search, repeat):
    return [bench.once(search) for _ in range(repeat)]


def decide(times, threshold, stat="min"):
    """stat（"min" か "median"）が threshold（秒）より大きければ "bad"。

    邪魔による遅れは「足される」だけなので、いちばん速い回（min）が本当の速さに近い。
    """
    value = min(times) if stat == "min" else statistics.median(times)
    return "bad" if value > threshold else "good"


def main(argv=None, folder="."):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--threshold", type=float, default=0.005)
    ap.add_argument("--stat", choices=["min", "median"], default="min")
    a = ap.parse_args(argv)
    try:
        search = bench.load_search(folder)
    except Exception:                         # 読みこめないコミットは、良いとも悪いとも言えない
        return 125
    return {"good": 0, "bad": 1}[decide(measure(search, a.repeat), a.threshold, a.stat)]


def run_bisect(repo, good, bad, script_args=(), env=None):
    """git bisect run で探す。(最初の悪いコミット, 調べた数, 飛ばした数)。終わったら bisect reset する。"""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
    git("bisect", "reset")
    git("bisect", "start", bad, good)
    r = git("bisect", "run", sys.executable, str(Path(__file__).resolve()), *script_args)
    log = git("bisect", "log").stdout
    # 出力の文は Git の版で変わる（新しい版は "is the first 'bad' commit" と引用符が付く）。
    # 見つかったかは文の形をゆるく確かめ、コミットは終わった時点の refs/bisect/bad（最初の悪いコミット）から取る
    found = re.search(r"is the first '?bad'? commit", r.stdout + r.stderr) is not None
    first = git("rev-parse", "refs/bisect/bad").stdout.strip() if found else None
    git("bisect", "reset")
    steps = len(re.findall(r"^git bisect (?:good|bad|skip) ", log, re.M))
    skips = len(re.findall(r"^git bisect skip ", log, re.M))
    return first, steps, skips


if __name__ == "__main__":
    sys.exit(main())
