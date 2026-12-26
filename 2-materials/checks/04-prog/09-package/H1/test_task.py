"""A01-PROG-009-H1 のチェック内容。"""

import base64
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from helpers import TARGET, load

PYPROJECT = '''[build-system]
requires = []
build-backend = "minibuild"
backend-path = ["."]

[project]
name = "Cafe.Tools-x"
version = "0.3.1"
description = "てすと"
requires-python = ">=3.11"
dependencies = ["uitho-points>=2.0,<3", "uitho-money~=1.2"]

[project.scripts]
cafe-hello = "cafe_tools.cli:hello"

[tool.minibuild]
packages = ["cafe_tools"]
'''


def project(tmp, pyproject=PYPROJECT):
    root = Path(tmp) / "proj"
    (root / "cafe_tools/sub").mkdir(parents=True)
    (root / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    (root / "cafe_tools/__init__.py").write_text("X = 1\n", encoding="utf-8")
    (root / "cafe_tools/cli.py").write_text("def hello():\n    print('こんにちは')\n", encoding="utf-8")
    (root / "cafe_tools/sub/__init__.py").write_text("", encoding="utf-8")
    (root / "cafe_tools/sub/__pycache__").mkdir()
    (root / "cafe_tools/sub/__pycache__/x.cpython-314.pyc").write_bytes(b"\0")
    (root / "notes.txt").write_text("入れない", encoding="utf-8")
    shutil.copy(TARGET / "uitho-points/minibuild.py", root / "minibuild.py")
    return root


def mb():
    return load("minibuild", TARGET / "uitho-points")


def test_1_部品():
    m = mb()
    assert m.dist_name("Cafe.Tools-x") == "cafe_tools_x" and m.dist_name("a--b__c") == "a_b_c"
    with tempfile.TemporaryDirectory() as tmp:
        p = m.read_project(project(tmp))
    assert p["name"] == "Cafe.Tools-x" and p["version"] == "0.3.1" and p["packages"] == ["cafe_tools"]
    assert p["dependencies"] == ["uitho-points>=2.0,<3", "uitho-money~=1.2"]
    assert p["scripts"] == {"cafe-hello": "cafe_tools.cli:hello"}
    assert m.wheel_name(p) == "cafe_tools_x-0.3.1-py3-none-any.whl"
    meta = m.metadata_text(p).splitlines()
    assert meta[:3] == ["Metadata-Version: 2.1", "Name: Cafe.Tools-x", "Version: 0.3.1"]
    for line in ["Summary: てすと", "Requires-Python: >=3.11", "Requires-Dist: uitho-points>=2.0,<3",
                 "Requires-Dist: uitho-money~=1.2"]:
        assert line in meta, line
    data = b"hello\n"
    want = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    assert m.record_line("a/b.py", data) == f"a/b.py,sha256={want},6"
    with tempfile.TemporaryDirectory() as tmp:
        bad = project(tmp, PYPROJECT.replace('version = "0.3.1"\n', ""))
        try:
            m.read_project(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("version がなければ ValueError")


def test_2_wheel_の中身():
    m = mb()
    with tempfile.TemporaryDirectory() as tmp:
        root = project(tmp)
        name = m.build(root, Path(tmp) / "out")
        assert name == "cafe_tools_x-0.3.1-py3-none-any.whl"
        with zipfile.ZipFile(Path(tmp) / "out" / name) as z:
            names = z.namelist()
            info = "cafe_tools_x-0.3.1.dist-info"
            assert sorted(n for n in names if not n.startswith(info)) == [
                "cafe_tools/__init__.py", "cafe_tools/cli.py", "cafe_tools/sub/__init__.py"], names
            for f in ("METADATA", "WHEEL", "RECORD", "entry_points.txt"):
                assert f"{info}/{f}" in names, f
            wheel = z.read(f"{info}/WHEEL").decode()
            for line in ("Wheel-Version: 1.0", "Root-Is-Purelib: true", "Tag: py3-none-any"):
                assert line in wheel.splitlines()
            ep = z.read(f"{info}/entry_points.txt").decode().splitlines()
            assert ep[0] == "[console_scripts]" and "cafe-hello = cafe_tools.cli:hello" in ep
            rec = z.read(f"{info}/RECORD").decode().splitlines()
            assert f"{info}/RECORD,," in rec
            for n in names:
                if n.endswith("/RECORD"):
                    continue
                assert m.record_line(n, z.read(n)) in rec, f"RECORD に {n} の正しい行がない"
            assert len(rec) == len(names)
        first = (Path(tmp) / "out" / name).read_bytes()
        m.build(root, Path(tmp) / "out2")
        assert (Path(tmp) / "out2" / name).read_bytes() == first, "同じ中身なら、同じ wheel（時刻をそろえる）"
        (root / "cafe_tools/sub/__init__.py").unlink()
        (root / "pyproject.toml").write_text(PYPROJECT.replace('["cafe_tools"]', '["cafe_tools/sub"]'), encoding="utf-8")
        try:
            m.build(root, Path(tmp) / "out3")
        except ValueError:
            pass
        else:
            raise AssertionError("__init__.py がないフォルダは ValueError")


def test_3_本物の_pip_で入る():
    with tempfile.TemporaryDirectory() as tmp:
        root = project(tmp, PYPROJECT.replace('dependencies = ["uitho-points>=2.0,<3", "uitho-money~=1.2"]',
                                              "dependencies = []"))
        env = Path(tmp) / "venv"
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
        py = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        r = subprocess.run([str(py), "-m", "pip", "install", "--no-index", "--no-cache-dir", str(root)],
                           capture_output=True, text=True)
        assert r.returncode == 0, "pip install に失敗：" + (r.stdout + r.stderr)[-800:]
        out = subprocess.run([str(py), "-c", "import importlib.metadata as m, cafe_tools; "
                              "print(m.version('Cafe.Tools-x'), cafe_tools.X)"], capture_output=True, text=True)
        assert out.stdout.split() == ["0.3.1", "1"], out.stdout + out.stderr
        cmd = env / ("Scripts/cafe-hello.exe" if sys.platform == "win32" else "bin/cafe-hello")
        assert subprocess.run([str(cmd)], capture_output=True, text=True).stdout.strip() == "こんにちは"
