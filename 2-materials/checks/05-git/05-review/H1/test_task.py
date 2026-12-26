"""A01-GIT-005-H1 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, load, small_repo


def scenario(tmp):
    return load("make_pr", TARGET / "tools").make(Path(tmp) / "shop")


def test_1_山田さんのプルリクエスト():
    p = load("prstats")
    with tempfile.TemporaryDirectory() as tmp:
        repo = scenario(tmp)
        ch = p.analyze(repo, "main", "yamada/refactor")
        assert len(ch) == 53 and [c.path for c in ch] == sorted(c.path for c in ch)
        s = p.summary(ch)
        assert s["total"] == 3418, s["total"]
        assert s["by_kind"] == {"code": {"files": 2, "lines": 22}, "format": {"files": 40, "lines": 2240},
                                "generated": {"files": 1, "lines": 1144}, "rename": {"files": 8, "lines": 0},
                                "test": {"files": 2, "lines": 12}}, s["by_kind"]
        assert s["review_lines"] == 34 and s["files"] == 53
        r = next(c for c in ch if c.path == "docs/guide/faq.md")
        assert (r.old_path, r.status, r.kind) == ("docs/faq.md", "R", "rename")
        o = next(c for c in ch if c.path == "shop/orders.py")
        assert (o.status, o.kind, o.added, o.deleted) == ("M", "code", 10, 8)
        assert p.api_changes(repo, "main", "yamada/refactor", ch) == [
            ("shop/orders.py", "cancel", "cancel(db, order_id, member_id)", "cancel(db, order_id)")]


def test_2_足す_消す_生成_ドキュメント():
    p = load("prstats")
    with tempfile.TemporaryDirectory() as tmp:
        repo, b, h = small_repo(tmp,
                                {"app/a.py": "def f(x):\n    return x\n\n\ndef _g():\n    pass\n", "docs/x.md": "# x\n",
                                 "app/c.py": "def keep(a, b=1):\n    return a\n"},
                                {"app/a.py": None, "app/b.py": "def h():\n    return 1\n", "docs/x.md": "# x\n\nもっと\n",
                                 "out/gen.txt": "1\n2\n3\n", ".gitattributes": "out/** linguist-generated=true\n",
                                 "app/c.py": "def keep(a, b=2):\n    return a\n", "tests/test_c.py": "x = 1\n"})
        ch = {c.path: c for c in p.analyze(repo, b, h)}
        assert (ch["app/a.py"].status, ch["app/a.py"].old_path, ch["app/a.py"].deleted) == ("D", "app/a.py", 6)
        assert (ch["app/b.py"].status, ch["app/b.py"].old_path, ch["app/b.py"].added) == ("A", None, 2)
        assert ch["docs/x.md"].kind == "docs"
        assert ch["out/gen.txt"].kind == "generated", "head の .gitattributes の linguist-generated を見る"
        assert ch["tests/test_c.py"].kind == "test"
        api = p.api_changes(repo, b, h, list(ch.values()))
        assert api == [("app/a.py", "f", "f(x)", None), ("app/c.py", "keep", "keep(a, b=1)", "keep(a, b=2)")], api


def test_3_字下げだけの変化():
    p = load("prstats")
    with tempfile.TemporaryDirectory() as tmp:
        before = "def pay(total, member):\n    if member:\n        total = total - 50\n        log(total)\n    return total\n"
        after = before.replace("        log(total)", "    log(total)")
        tidy = "def pay(total,member):\n    if member:\n        total=total-50\n        log(total)\n    return total\n"
        repo, b, h = small_repo(tmp, {"pay.py": before, "same.py": before, "notes.txt": "a b\n"},
                                {"pay.py": after, "same.py": tidy, "notes.txt": "a  b\n"})
        ch = {c.path: c for c in p.analyze(repo, b, h)}
        assert ch["same.py"].kind == "format"
        assert ch["notes.txt"].kind == "format"
        assert ch["pay.py"].kind == "code", "Python では字下げが意味を持つ。-w で差がなくても、構文の木を比べる"
