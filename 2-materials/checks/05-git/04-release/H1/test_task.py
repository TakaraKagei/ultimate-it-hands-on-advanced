"""A01-GIT-004-H1 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, load


def test_1_入力を読む():
    r = load("rules")
    z = "0" * 40
    text = f"{z} {'a' * 40} refs/heads/main\n{'b' * 40} {z} refs/tags/v1.0.0\n\n"
    assert r.parse_updates(text) == [(z, "a" * 40, "refs/heads/main"), ("b" * 40, z, "refs/tags/v1.0.0")]
    assert r.ZERO == z


def test_2_いろいろなpush():
    load("rules")
    tp = load("try_pushes", TARGET / "tools")
    with tempfile.TemporaryDirectory() as tmp:
        results = tp.run_all(tmp, TARGET / "rules.py")
    wrong = [f"{name}（{'受け付けた' if acc else '断った'}）" for name, exp, acc, _ in results if acc != exp]
    assert not wrong, "決まりどおりでない：" + "、".join(wrong)
    codes = {name: " ".join(m) for name, exp, acc, m in results}
    assert "unsigned" in codes["アリスが署名せずに main へ"]
    assert "bad" in codes["アリスの名前で、許していない鍵の署名"]
    assert "main-force" in codes["push 済みのコミットを書きかえて force push"]
    assert "main-delete" in codes["main を消す"]
    assert "tag-change" in codes["v1.0.0 のタグを別のコミットへ動かす"]
    assert "tag-not-on-main" in codes["main にないコミットに v1.1.0 を付ける"]


def test_3_check_updateを直接():
    r = load("rules")
    st = load("setup", TARGET / "tools")
    tp = load("try_pushes", TARGET / "tools")
    with tempfile.TemporaryDirectory() as tmp:
        p = st.make(Path(tmp) / "lab", TARGET / "rules.py")
        a = p["alice"]
        old = st.run(a, "git", "rev-parse", "HEAD").stdout.strip()
        tp.commit(a, "x.py", "feat: x", 50)
        tp.commit(a, "y.py", "feat: y", 51, sign=False)
        tp.commit(a, "z.py", "feat: z", 52)
        new = st.run(a, "git", "rev-parse", "HEAD").stdout.strip()
        mid = st.run(a, "git", "rev-parse", "HEAD~1").stdout.strip()
        got = r.check_update(a, old, new, "refs/heads/main", str(p["allowed"]))
        assert got == [("unsigned", mid)], got
        assert r.check_update(a, r.ZERO, new, "refs/heads/other", str(p["allowed"])) == []
        assert r.check_update(a, r.ZERO, old, "refs/tags/v0.9.0", str(p["allowed"]), main_tip=new) == []
        assert r.check_update(a, r.ZERO, new, "refs/tags/v2.0.0", str(p["allowed"]), main_tip=old) == [("tag-not-on-main", "refs/tags/v2.0.0")]
