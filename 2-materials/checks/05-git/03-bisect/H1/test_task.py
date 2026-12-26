"""A01-GIT-003-H1 のチェック内容。"""

import subprocess
import tempfile
from pathlib import Path

from helpers import TARGET, git, load


def test_1_一列の履歴():
    b = load("mybisect")
    cand, tested = b.bisect_linear(100, lambda i: "bad" if i >= 37 else "good")
    assert cand == [37]
    assert tested == [49, 24, 36, 42, 39, 37], tested
    skip = {49, 50, 48}
    cand, tested = b.bisect_linear(100, lambda i: "skip" if i in skip else ("bad" if i >= 37 else "good"))
    assert cand == [37] and tested[:4] == [49, 50, 48, 51], tested
    broken = set(range(30, 45))
    cand, tested = b.bisect_linear(100, lambda i: "skip" if i in broken else ("bad" if i >= 37 else "good"))
    assert cand == list(range(30, 45)) + [45], "あいだが全部調べられないときは、候補を全部返す"
    cand, tested = b.bisect_linear(2, lambda i: "bad")
    assert cand == [1] and tested == []


def small():
    # a ← b ← c ← m ← e      （m は c と y をマージ）
    #       ↖ x ← y ↗
    return {"a": [], "b": ["a"], "c": ["b"], "x": ["b"], "y": ["x"], "m": ["c", "y"], "e": ["m"]}


def test_2_候補と真ん中():
    b = load("mybisect")
    p = small()
    assert b.ancestors(p, "m") == {"a", "b", "c", "x", "y", "m"}
    assert b.ancestors(p, "m", first_parent=True) == {"a", "b", "c", "m"}
    assert b.candidates(p, ["b"], "e") == {"c", "x", "y", "m", "e"}
    assert b.candidates(p, ["b", "x"], "e") == {"c", "y", "m", "e"}
    assert b.candidates(p, ["b"], "e", first_parent=True) == {"c", "m", "e"}
    assert b.midpoint(p, ["b"], "e") == "y", "y は候補5つを2つ（x・y）と3つに分ける"
    assert b.midpoint(p, ["b"], "e", skip={"y"}) == "c", "同じ分け方（1と4）なら ID（名前）の小さいもの"
    assert b.midpoint(p, ["m"], "e") is None
    first, tested = b.bisect_dag(p, "b", "e", lambda c: "bad" if c in {"y", "m", "e"} else "good")
    assert first == "y", first


def history(tmp):
    mk = load("make_history", TARGET / "tools")
    return mk.make(Path(tmp) / "h")


def test_3_本物の履歴で探す():
    b = load("mybisect")
    bench = load("bench", TARGET / "tools")
    with tempfile.TemporaryDirectory() as tmp:
        repo = history(tmp)
        slow = git("log", "--format=%H", "--grep=重なりの確かめ方", cwd=repo)

        def test(c):
            git("checkout", "-q", c, cwd=repo)
            try:
                search = bench.load_search(repo)
            except Exception:
                return "skip"
            return "bad" if min(bench.once(search) for _ in range(3)) > 0.005 else "good"

        parents = b.load_parents(repo)
        assert len(parents) == int(git("rev-list", "--count", "--all", cwd=repo))
        v1, v2 = git("rev-parse", "v1.0", cwd=repo), git("rev-parse", "v2.0", cwd=repo)
        first, tested = b.bisect_dag(parents, v1, v2, test)
        assert first == slow, "最初の遅いコミットが見つからない"
        assert len(tested) <= 10, f"{len(tested)} 回は多すぎる（約200個なら8回くらい）"
        merge, tested2 = b.bisect_dag(parents, v1, v2, test, first_parent=True)
        assert git("log", "-1", "--format=%s", merge, cwd=repo).startswith("Merge feature/")
        assert git("merge-base", "--is-ancestor", slow, merge, cwd=repo, check=False) == ""
        assert merge in git("rev-list", "--first-parent", "v2.0", cwd=repo).split()
        assert len(tested2) < len(tested)
