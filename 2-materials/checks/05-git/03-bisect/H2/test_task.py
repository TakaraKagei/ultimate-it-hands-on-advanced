"""A01-GIT-003-H2 のチェック内容。"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from helpers import TARGET, git, load


def test_1_判定():
    s = load("speedcheck")
    assert s.decide([0.001, 0.2, 0.3], 0.005) == "good", "既定はいちばん速い回（min）で決める"
    assert s.decide([0.001, 0.2, 0.3], 0.005, "median") == "bad"
    assert s.decide([0.02, 0.03], 0.005) == "bad"
    assert s.decide([0.005], 0.005) == "good", "threshold と同じなら good"


def test_2_終了コード():
    s = load("speedcheck")
    mk = load("make_history", TARGET / "tools")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:   # git が裏で .git に書いても失敗にしない
        d = Path(tmp)
        (d / "menu_search.py").write_text(mk.BASE)
        assert s.main([], folder=d) == 0
        (d / "menu_search.py").write_text(mk.BASE.replace("seen = set()", "seen = []").replace("seen.add(key)", "seen.append(key)"))
        assert s.main([], folder=d) == 1
        assert s.main(["--threshold", "10"], folder=d) == 0
        (d / "menu_search.py").write_text(mk.BASE + "\ndef unfinished(:\n")
        assert s.main([], folder=d) == 125, "読みこめないときは 125（調べられない）"


def test_3_git_bisect_run():
    s = load("speedcheck")
    mk = load("make_history", TARGET / "tools")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:   # git が裏で .git に書いても失敗にしない
        repo = mk.make(Path(tmp) / "h")
        slow = git("log", "--format=%H", "--grep=重なりの確かめ方", cwd=repo)
        first, steps, skips = s.run_bisect(repo, "v1.0", "v2.0")
        if first != slow:
            info = []
            for tag in ("v1.0", "v2.0"):
                git("checkout", "-q", tag, cwd=repo)
                r = subprocess.run([sys.executable, str(TARGET / "speedcheck.py")], cwd=repo, capture_output=True, text=True)
                info.append(f"{tag}：終了コード {r.returncode} {r.stderr.strip()[-120:]}")
            git("checkout", "-q", "main", cwd=repo, check=False)
            run = [["git", "-C", str(repo), "bisect", "start", "v2.0", "v1.0"],
                   ["git", "-C", str(repo), "bisect", "run", sys.executable, str(TARGET / "speedcheck.py")]]
            for cmd in run:
                r = subprocess.run(cmd, capture_output=True, text=True)
                info.append(f"{cmd[3]}：{r.returncode} {(r.stdout + r.stderr).strip()[-300:]}")
            subprocess.run(["git", "-C", str(repo), "bisect", "reset"], capture_output=True)
            raise AssertionError("git bisect run で、最初の遅いコミットが見つからない（" + " ／ ".join(info) + f"、見つけたもの {first}）")
        assert 6 <= steps <= 12 and skips >= 0
        assert git("bisect", "log", cwd=repo, check=False) == "", "終わったら git bisect reset している"
        env = {**os.environ, "UITHO_NOISE": "0.2"}
        hits = sum(s.run_bisect(repo, "v1.0", "v2.0", ["--repeat", "5"], env=env)[0] == slow for _ in range(3))
        assert hits == 3, f"邪魔が入ると {3 - hits}/3 回まちがえた（min で決めているか）"
