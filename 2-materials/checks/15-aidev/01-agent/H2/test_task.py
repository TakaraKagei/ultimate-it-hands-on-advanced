"""A01-AIDEV-001-H2 のチェック内容。"""

import os
import shutil
import tempfile
from pathlib import Path

import pytest
from helpers import TARGET, load


def _tmp():
    return Path(tempfile.mkdtemp())


def _shop(tmp):
    shop = tmp / "shop"
    shutil.copytree(TARGET / "fixtures" / "shop", shop)
    return shop


def test_1_作業フォルダから出ない():
    tmp_path = _tmp()
    t = load("tools")
    root = tmp_path / "root"
    (root / "a").mkdir(parents=True)
    assert t.safe_path(root, "a/x.txt") == (root / "a" / "x.txt").resolve()
    for bad in ["../secret", "/etc/passwd", "a/../../x"]:
        with pytest.raises(PermissionError):
            t.safe_path(root, bad)
    os.symlink(tmp_path, root / "link")
    with pytest.raises(PermissionError):
        t.safe_path(root, "link/x")


def test_2_長い結果を縮める():
    t = load("tools")
    assert t.truncate("abc", 10) == "abc"
    s = t.truncate("a" * 50 + "b" * 50, 20)
    assert s.startswith("a" * 10) and s.endswith("b" * 10) and "80" in s


def test_3_道具の形():
    tmp_path = _tmp()
    t = load("tools")
    tools = t.make_tools(_shop(tmp_path))
    assert set(tools) == {"list_files", "read_file", "edit_file", "run_tests"}
    for tool in tools.values():
        assert tool.input_schema["type"] == "object" and tool.description
    assert tools["edit_file"].input_schema["required"] == ["path", "old", "new"]


def test_4_読む直すテスト():
    tmp_path = _tmp()
    t = load("tools")
    shop = _shop(tmp_path)
    tools = t.make_tools(shop)
    assert "price.py" in tools["list_files"].fn().splitlines()
    assert "RATE_TAKEOUT" in tools["read_file"].fn(path="price.py")
    with pytest.raises(FileNotFoundError):
        tools["read_file"].fn(path="src/price.py")
    with pytest.raises(ValueError):
        tools["edit_file"].fn(path="price.py", old="RATE", new="X")
    out = tools["run_tests"].fn()
    assert "3 failed" in out and "省略" in out
    tools["edit_file"].fn(path="price.py", old="    rate = RATE_EAT_IN\n", new="    rate = RATE_TAKEOUT if takeout else RATE_EAT_IN\n")
    assert "303 passed" in tools["run_tests"].fn()
