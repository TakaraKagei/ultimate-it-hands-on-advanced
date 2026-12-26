"""A01-GIT-004-H2 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, load


def test_1_メッセージを読む():
    r = load("release")
    assert r.parse_message("feat(menu): 並べ替え") == {"type": "feat", "scope": "menu", "breaking": False, "subject": "並べ替え"}
    assert r.parse_message("fix!: 引数を変える")["breaking"] is True
    assert r.parse_message("refactor: 整える\n\nBREAKING CHANGE: 順番が変わる")["breaking"] is True
    assert r.parse_message("refactor: 整える\n\n本文に BREAKING CHANGE: と書いただけ")["breaking"] is False
    assert r.parse_message("検索を速くした") is None
    assert r.parse_message("Feat: 大文字") is None
    assert r.parse_message("feat:空白なし") is None
    assert r.parse_message("") is None


def test_2_次の版():
    r = load("release")
    assert r.next_version("v1.4.2", ["fix: a", "docs: b"]) == "v1.4.3"
    assert r.next_version("1.4.2", ["fix: a", "feat: b"]) == "v1.5.0"
    assert r.next_version("v1.4.2", ["feat: b", "chore!: c"]) == "v2.0.0"
    assert r.next_version("v1.4.2", ["docs: b", "ただの文"]) is None


def test_3_リリースノート():
    r = load("release")
    commits = [("1" * 40, "feat(menu): 並べ替え"), ("2" * 40, "fix: 空白"), ("3" * 40, "docs: 説明"),
               ("4" * 40, "速くした"), ("5" * 40, "feat(points)!: 税こみ"), ("6" * 40, "fix(menu): 同じ名前")]
    want = "\n".join(["## v2.0.0", "", "### 互換性のない変更", "", "- **points**：税こみ（`5555555`）", "",
                      "### 新しい機能", "", "- **menu**：並べ替え（`1111111`）", "",
                      "### 直したこと", "", "- 空白（`2222222`）", "- **menu**：同じ名前（`6666666`）", "",
                      "形の決まりに合わないコミットが 1 個あり、ノートに入れていません。", ""])
    assert r.release_notes("v2.0.0", commits) == want
    assert r.release_notes("v1.0.1", [("7" * 40, "fix: a")]) == "## v1.0.1\n\n### 直したこと\n\n- a（`7777777`）\n"


def test_4_履歴から():
    r = load("release")
    st = load("setup", TARGET / "tools")
    tp = load("try_pushes", TARGET / "tools")
    with tempfile.TemporaryDirectory() as tmp:
        p = st.make(Path(tmp) / "lab", TARGET / "rules.py")
        a = p["alice"]
        assert r.latest_tag(a) == "v1.0.0"
        tp.commit(a, "x.py", "feat: x", 50)
        tp.commit(a, "y.py", "fix: y\n\n本文", 51)
        got = r.collect(a, "v1.0.0")
        assert [m for _, m in got] == ["feat: x", "fix: y\n\n本文"], got
        assert all(len(s) == 40 for s, _ in got)
        assert len(r.collect(a, None)) == 4
        with tempfile.TemporaryDirectory() as empty:
            st.run(empty, "git", "init", "-q")
            assert r.latest_tag(empty) is None
