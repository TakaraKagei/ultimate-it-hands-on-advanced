"""A01-GIT-001-H1 のチェック内容。"""

import os
import shutil
import stat
import tempfile
import zlib
from pathlib import Path

from helpers import TARGET, git, load


def test_1_オブジェクトのID():
    m = load("minigit")
    assert m.object_id("blob", b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "x.txt"
        for data in (b"coffee,450\n", "こもれび\n".encode(), bytes(range(256))):
            p.write_bytes(data)
            assert m.object_id("blob", data) == git("hash-object", str(p), cwd=tmp), data[:10]
        sha256 = Path(tmp) / "s"
        sha256.mkdir()
        git("init", "-q", "--object-format=sha256", cwd=sha256)
        p.write_bytes(b"latte,520\n")
        assert m.object_id("blob", b"latte,520\n", "sha256") == git("hash-object", str(p), cwd=sha256)


def test_2_書いて読む():
    m = load("minigit")
    with tempfile.TemporaryDirectory() as tmp:
        m.init(tmp)
        assert (Path(tmp) / ".git/HEAD").read_text() == "ref: refs/heads/main\n"
        oid = m.write_object(tmp, "blob", b"cake,480\n")
        f = Path(tmp) / ".git/objects" / oid[:2] / oid[2:]
        assert f.exists(), "objects/先頭2文字/残り38文字 に置く"
        assert zlib.decompress(f.read_bytes()) == b"blob 9\0cake,480\n"
        assert m.read_object(tmp, oid) == ("blob", b"cake,480\n")
        assert git("cat-file", "-p", oid, cwd=tmp) == "cake,480"
        before = f.stat().st_mtime_ns
        assert m.write_object(tmp, "blob", b"cake,480\n") == oid
        assert f.stat().st_mtime_ns == before, "同じ中身はもう一度書かない"
        f.chmod(0o644)
        f.write_bytes(zlib.compress(b"blob 99\0cake,480\n"))
        try:
            m.read_object(tmp, oid)
        except ValueError:
            pass
        else:
            raise AssertionError("見出しの大きさと中身が合わなければ ValueError")


def test_3_ツリーとコミットが本物と同じ():
    m = load("minigit")
    with tempfile.TemporaryDirectory() as tmp:
        real, mine = Path(tmp) / "real", Path(tmp) / "mine"
        shutil.copytree(TARGET / "sample", real)
        (real / "empty").mkdir()
        (real / "a b.txt").write_text("空白のある名前\n")
        (real / "src-x").mkdir()
        (real / "src-x" / "z.txt").write_text("並べ方\n")
        (real / "run.sh").chmod(0o755)
        shutil.copytree(real, mine)
        git("init", "-q", "-b", "main", cwd=real)
        git("add", "-A", cwd=real)
        t1 = git("write-tree", cwd=real)
        c1 = git("commit-tree", t1, "-m", "最初のメニュー", cwd=real)
        c1b = git("commit-tree", t1, "-p", c1, "-m", "2つめ\n\n本文", cwd=real)
        m.init(mine)
        t2 = m.write_tree(mine, mine)
        assert t2 == t1, "ツリーの ID が本物の git write-tree と違う（並べ方・mode・空のフォルダを確かめる）"
        c2 = m.commit(mine, t2, [], "最初のメニュー")
        assert c2 == c1, "コミットの ID が本物の git commit-tree と違う"
        assert m.commit(mine, t2, [c2], "2つめ\n\n本文") == c1b
        m.update_ref(mine, "refs/heads/main", c1b)
        assert m.head_commit(mine) == c1b
        assert git("fsck", "--strict", cwd=mine, check=False) == ""
        assert git("log", "--format=%s", cwd=mine).splitlines() == ["2つめ", "最初のメニュー"]
    with tempfile.TemporaryDirectory() as tmp:
        m.init(tmp)
        assert m.head_commit(tmp) is None
        (Path(tmp) / "only_empty").mkdir()
        assert m.write_tree(tmp, tmp) is None, "ファイルが1つもないフォルダは None"
