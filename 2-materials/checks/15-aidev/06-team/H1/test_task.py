"""A01-AIDEV-006-H1 のチェック内容。"""

import copy

from helpers import TARGET, load


def _layers():
    return load("settings_merge").load_layers(TARGET / "fixtures" / "settings")


def test_1_層を読む():
    ls = _layers()
    assert list(ls) == ["user", "project", "local", "cli", "managed"]
    assert ls["cli"] == {"model": "haiku"}


def test_2_強い層が勝つ():
    m, origin = load("settings_merge").merge(_layers())
    assert m["model"] == "haiku" and origin["model"] == "cli"
    assert m["env"]["KOMOREBI_ENV"] == "dev" and origin["env.KOMOREBI_ENV"] == "managed"
    assert m["env"]["EDITOR"] == "vim"
    assert m["permissions"]["defaultMode"] == "acceptEdits"


def test_3_リストはつなげる():
    m, origin = load("settings_merge").merge(_layers())
    allow = m["permissions"]["allow"]
    assert "Bash(git status)" in allow and "Bash(python -m unittest *)" in allow and "Bash(*)" in allow
    deny = m["permissions"]["deny"]
    assert {"Bash(psql *)", "Read(.env)", "Read(~/.ssh/**)"} <= set(deny)
    assert len(deny) == len(set(deny))
    assert ("Bash(psql *)", "managed") in origin["permissions.deny"]
    assert len(m["hooks"]["PreToolUse"]) == 2


def test_4_重なりは1つ():
    sm = load("settings_merge")
    ls = {"user": {"permissions": {"allow": ["Read", "Bash(ls)"]}}, "project": {"permissions": {"allow": ["Read"]}}}
    m, _ = sm.merge(ls)
    assert m["permissions"]["allow"] == ["Read", "Bash(ls)"]


def test_5_管理者だけの規則():
    sm = load("settings_merge")
    ls = copy.deepcopy(_layers())
    ls["managed"]["allowManagedPermissionRulesOnly"] = True
    ls["managed"]["allowManagedHooksOnly"] = True
    m, _ = sm.merge(ls)
    assert m["permissions"].get("allow", []) == []
    assert set(m["permissions"]["deny"]) == {"Bash(psql *)", "Read(~/.ssh/**)", "Bash(git push --force *)"}
    assert m["permissions"]["defaultMode"] == "acceptEdits"
    assert "hooks" not in m or not m["hooks"].get("PreToolUse")
    assert _layers()["local"]["permissions"]["allow"], "元の設定を書きかえないでください"


def test_6_説明():
    lines = load("settings_merge").explain("env.KOMOREBI_ENV", _layers())
    assert lines[0].startswith("managed") and '"dev"' in lines[0]
    assert '"prod"' in lines[2]
    assert lines[-1].startswith("→") and "dev" in lines[-1] and "managed" in lines[-1]
