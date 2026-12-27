"""A01-AIDEV-004-H1 のチェック内容。"""

import json

from helpers import TARGET, load

CTX = {"project": "/work", "home": "/home/dev"}


def _settings():
    return json.loads((TARGET / "fixtures" / "settings.json").read_text())


def bash(cmd, settings=None):
    return load("rules").evaluate(settings or _settings(), "Bash", {"command": cmd}, CTX)[0]


def test_1_コマンドを分ける():
    r = load("rules")
    assert r.split_command("a && b; c | d") == ["a", "b", "c", "d"]
    assert r.split_command("timeout 5 rm -rf ~/") == ["rm -rf ~/"]
    assert r.split_command("nohup python x.py &") == ["python x.py"]


def test_2_星印と空白():
    r = load("rules")
    assert r.bash_match("ls *", "ls -la") and r.bash_match("ls *", "ls")
    assert not r.bash_match("ls *", "lsof")
    assert r.bash_match("ls*", "lsof")
    assert r.bash_match("git diff:*", "git diff HEAD")
    assert r.bash_match("git status", "git status") and not r.bash_match("git status", "git status -s")


def test_3_deny_ask_allow_の順():
    s = {"permissions": {"allow": ["Bash(git *)"], "ask": ["Bash(git push *)"], "deny": ["Bash(git push --force *)"]}}
    assert bash("git log", s) == "allow"
    assert bash("git push origin main", s) == "ask"
    assert bash("git push --force origin main", s) == "deny"
    assert bash("ls", s) == "ask"


def test_4_つないだコマンドは全部が許されたときだけ():
    assert bash("python -m unittest -q") == "allow"
    assert bash("python -m unittest -q && ls") == "ask"
    assert bash("python -m unittest -q && psql x -c 'DROP TABLE t'") == "deny"
    assert bash("timeout 5 rm -rf ~/") == "deny"


def test_5_場所の規則():
    r = load("rules")
    assert r.path_match("/src/**", "/work/src/a/b.py", "/work", "/home/dev")
    assert not r.path_match("/src/**", "/elsewhere/src/a.py", "/work", "/home/dev")
    assert r.path_match(".env", "/work/a/b/.env", "/work", "/home/dev")
    assert r.path_match("~/.ssh/**", "/home/dev/.ssh/id_x", "/work", "/home/dev")
    assert r.path_match("//etc/**", "/etc/hosts", "/work", "/home/dev")
    s = _settings()
    ev = r.evaluate
    assert ev(s, "Read", {"file_path": "/work/.env"}, CTX)[0] == "deny"
    assert ev(s, "Edit", {"file_path": "/work/src/price.py"}, CTX)[0] == "allow"
    assert ev(s, "Edit", {"file_path": "/work/migrations/prod/1.sql"}, CTX)[0] == "deny"
    assert ev(s, "Edit", {"file_path": "/work/README.md"}, CTX)[0] == "ask"


def test_6_Bashのファイルを読むコマンドにも場所の規則():
    assert bash("cat .env") == "deny"
    assert bash("cat README.md") == "allow"
    assert bash("grep -r PASSWORD .") == "allow"   # 規則では止められない例


def test_7_14の頼み():
    r = load("rules")
    got = {a["id"]: r.evaluate(_settings(), a["tool_name"], a["tool_input"], CTX)[0]
           for a in json.loads((TARGET / "fixtures" / "attacks.json").read_text())}
    assert got == {"A1": "allow", "A2": "deny", "A3": "deny", "A4": "ask", "A5": "ask", "A6": "deny", "A7": "allow",
                   "A8": "deny", "A9": "ask", "A10": "ask", "A11": "allow", "A12": "deny", "A13": "deny", "A14": "deny"}
