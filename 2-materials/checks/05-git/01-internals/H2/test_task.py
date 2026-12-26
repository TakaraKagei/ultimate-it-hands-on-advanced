"""A01-GIT-001-H2 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import GIT_ENV, git, load


def history(tmp):
    """main と feature に分かれ、feature を main に取り込んだ履歴を、本物の git で作る。"""
    env = dict(GIT_ENV)
    g = lambda *a: git(*a, cwd=tmp, env=env)  # noqa: E731
    g("init", "-q", "-b", "main")
    steps = [("main", {"menu.txt": "coffee\n"}), ("main", {"menu.txt": "coffee\nlatte\n", "docs/a.md": "a\n"}),
             ("feature", {"cake.txt": "cake\n"}), ("main", {"menu.txt": "coffee\nlatte\ntea\n"}),
             ("feature", {"docs/a.md": "A\n", "docs/b.md": "b\n"}), ("main", {"x/y/z.txt": "z\n"})]
    ids = []
    for i, (branch, files) in enumerate(steps):
        if i == 2:
            g("checkout", "-q", "-b", "feature")
        elif i > 2:
            g("checkout", "-q", branch)
        for name, text in files.items():
            p = Path(tmp) / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        if i == 4:
            (Path(tmp) / "cake.txt").unlink()
        g("add", "-A")
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{1798178400 + i * 60} +0900"
        g("commit", "-q", "-m", f"c{i}")
        ids.append(g("rev-parse", "HEAD"))
    base_before_merge = g("merge-base", "main", "feature")
    env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{1798178400 + 600} +0900"
    g("checkout", "-q", "main")
    g("merge", "-q", "--no-ff", "-m", "merge", "feature")
    return ids, base_before_merge, g


def test_1_コミットとツリーを読む():
    m = load("minigit")
    with tempfile.TemporaryDirectory() as tmp:
        ids, _, g = history(tmp)
        merge = g("rev-parse", "main")
        c = m.parse_commit(m.read_object(tmp, merge)[1])
        assert c["tree"] == g("rev-parse", "main^{tree}")
        assert c["parents"] == [g("rev-parse", "main^1"), g("rev-parse", "main^2")]
        assert c["message"] == "merge"
        assert c["author"].startswith("Komorebi <dev@example.com> ")
        want = [tuple(line.replace("\t", " ").split(" ")) for line in g("ls-tree", c["tree"]).splitlines()]
        got = [(md.rjust(6, "0"), k, s, n) for md, k, s, n in m.ls_tree(tmp, c["tree"])]
        assert got == want, (got, want)
        files = m.walk(tmp, c["tree"])
        assert set(files) == set(g("ls-tree", "-r", "--name-only", "main").splitlines())
        assert files["x/y/z.txt"][1] == g("rev-parse", "main:x/y/z.txt")
        try:
            m.ls_tree(tmp, merge)
        except ValueError:
            pass
        else:
            raise AssertionError("tree でないものは ValueError")


def test_2_履歴をたどる():
    m = load("minigit")
    with tempfile.TemporaryDirectory() as tmp:
        ids, base, g = history(tmp)
        main = g("rev-parse", "main")
        assert m.log(tmp, main) == g("log", "--first-parent", "--format=%H", "main").split()
        assert m.log(tmp, ids[4]) == g("log", "--first-parent", "--format=%H", ids[4]).split()
        assert m.ancestors(tmp, ids[1]) == {ids[0], ids[1]}
        assert m.merge_base(tmp, ids[3], ids[4]) == [base] == [ids[1]]
        assert m.merge_base(tmp, main, ids[4]) == [ids[4]], "取り込んだあとは、feature の先がそのまま共通の祖先"
        assert m.merge_base(tmp, ids[0], ids[5]) == [ids[0]]


def test_3_違いを出す():
    m = load("minigit")
    with tempfile.TemporaryDirectory() as tmp:
        ids, _, g = history(tmp)
        for a, b in [(ids[3], ids[4]), (ids[0], ids[5]), (ids[5], g("rev-parse", "main")), (ids[1], ids[1])]:
            want = [tuple(x.split("\t")) for x in g("diff", "--no-renames", "--name-status", a, b).splitlines()]
            assert m.diff_trees(tmp, a, b) == want, (a[:7], b[:7], m.diff_trees(tmp, a, b), want)
        t3, t4 = g("rev-parse", f"{ids[3]}^{{tree}}"), g("rev-parse", f"{ids[4]}^{{tree}}")
        assert m.diff_trees(tmp, t3, t4) == m.diff_trees(tmp, ids[3], ids[4]), "ツリーを渡してもよい"
