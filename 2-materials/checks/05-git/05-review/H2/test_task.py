"""A01-GIT-005-H2 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, git, load, small_repo


def test_1_組を決める():
    s = load("splitpr")
    p = load("prstats", TARGET)
    assert s.module_key("shop/points.py") == "points" and s.module_key("tests/test_points.py") == "points"
    with tempfile.TemporaryDirectory() as tmp:
        repo = load("make_pr", TARGET / "tools").make(Path(tmp) / "shop")
        ch = p.analyze(repo, "main", "yamada/refactor")
        g = s.plan(ch)
        assert [(n, len(x)) for n, x in g] == [("rename", 8), ("format", 40), ("generated", 1),
                                               ("code:orders", 2), ("code:points", 2)], [(n, len(x)) for n, x in g]
        assert g[3][1] == ["shop/orders.py", "tests/test_orders.py"]


def test_2_積み重ねる():
    s = load("splitpr")
    p = load("prstats", TARGET)
    with tempfile.TemporaryDirectory() as tmp:
        repo = load("make_pr", TARGET / "tools").make(Path(tmp) / "shop")
        ch = p.analyze(repo, "main", "yamada/refactor")
        stack = s.build(repo, "main", "yamada/refactor", ch, s.plan(ch))
        assert [b for b, *_ in stack] == ["split/1-rename", "split/2-format", "split/3-generated",
                                          "split/4-code-orders", "split/5-code-points"]
        assert stack[-1][2] == git("rev-parse", "yamada/refactor^{tree}", cwd=repo), "最後のツリーが head と違う"
        prev = git("rev-parse", "main", cwd=repo)
        for branch, commit, tree, n in stack:
            assert git("rev-parse", branch, cwd=repo) == commit
            assert git("rev-parse", f"{commit}^", cwd=repo) == prev, "前の組のコミットの上に積む"
            assert git("rev-parse", f"{commit}^{{tree}}", cwd=repo) == tree
            prev = commit
        names = git("diff", "--no-renames", "--name-only", "main", "split/1-rename", cwd=repo).split()
        assert len(names) == 16 and all(x.startswith("docs/") for x in names)
        assert git("diff", "main", "split/3-generated", "--", "shop/orders.py", cwd=repo) == "", "コードは code の組まで変えない"
        assert git("status", "--porcelain", cwd=repo) == "", "作業フォルダと索引を変えない"


def test_3_名前を変えて中身も変えたファイル():
    s = load("splitpr")
    p = load("prstats", TARGET)
    with tempfile.TemporaryDirectory() as tmp:
        body = "".join(f"line {i}\n" for i in range(30))
        repo, b, h = small_repo(tmp, {"app/old.py": body, "app/gone.py": "x = 1\n"},
                                {"app/new.py": body.replace("line 3\n", "LINE 3\n"), "app/gone.py": None},
                                renames=[("app/old.py", "app/new.py")])
        ch = p.analyze(repo, b, h)
        g = s.plan(ch)
        assert [n for n, _ in g] == ["rename", "code:gone", "code:new"], g
        stack = s.build(repo, b, h, ch, g, prefix="pr/")
        assert git("show", f"{stack[0][1]}:app/new.py", cwd=repo) == body.rstrip("\n"), "rename の組では、中身は古いまま場所だけ動かす"
        assert stack[-1][2] == git("rev-parse", f"{h}^{{tree}}", cwd=repo)
        assert git("rev-parse", "--verify", "-q", "refs/heads/pr/3-code-new", cwd=repo) != ""
