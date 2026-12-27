"""A01-OS-005-H2 模範解答：sudoers の決まりを読み、誰が何を root でできるかを判定し、危ない書き方を見つける。"""

import fnmatch
import re
from dataclasses import dataclass

ESCAPES = {"less", "more", "vi", "vim", "nano", "find", "tar", "awk", "python3", "python", "perl", "bash", "sh",
           "env", "man", "git", "zip", "cp", "tee"}
WRITABLE = ("/home/", "/tmp/", "/srv/", "/work/", "/var/tmp/")


@dataclass
class Rule:
    line: int
    who: str            # 'yamada' または '%data'
    runas: str          # 'root'・'ALL' など
    nopasswd: bool
    command: str        # '/usr/bin/less /var/log/*' や 'ALL'


def parse(text):
    """Rule のリスト。Cmnd_Alias を展開し、タグ（NOPASSWD:）は、そのあとのコマンドにも続けて効かせる。"""
    aliases, rules = {}, []
    for no, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("Cmnd_Alias"):
            name, cmds = line[len("Cmnd_Alias"):].split("=", 1)
            aliases[name.strip()] = [c.strip() for c in cmds.split(",")]
            continue
        m = re.match(r"(\S+)\s+\S+\s*=\s*(?:\(([^)]*)\))?\s*(.*)", line)
        if not m:
            continue
        who, runas, rest = m.group(1), (m.group(2) or "root").strip(), m.group(3)
        nopasswd = False
        for item in [c.strip() for c in rest.split(",")]:
            if item.startswith("NOPASSWD:"):
                nopasswd, item = True, item[len("NOPASSWD:"):].strip()
            elif item.startswith("PASSWD:"):
                nopasswd, item = False, item[len("PASSWD:"):].strip()
            for cmd in aliases.get(item, [item]):
                rules.append(Rule(no, who, runas, nopasswd, cmd))
    return rules


def command_matches(pattern, command):
    """sudoers の決まり：ALL はなんでも。引数なしの書き方は、どの引数でもよい。"" は引数なしだけ。* は空白もふくめて何にでも合う。"""
    if pattern == "ALL":
        return True
    p_path, _, p_args = pattern.partition(" ")
    c_path, _, c_args = command.partition(" ")
    if not fnmatch.fnmatchcase(c_path, p_path):
        return False
    if not p_args:
        return True
    if p_args == '""':
        return c_args == ""
    return fnmatch.fnmatchcase(c_args, p_args)


def allowed(rules, user, groups, command, runas="root"):
    """(できるか, パスワードなしか)。合う決まりが複数あれば、最後のものを使う。"""
    hit = None
    for r in rules:
        who_ok = r.who == user or r.who == "ALL" or (r.who.startswith("%") and r.who[1:] in groups)
        run_ok = r.runas in ("ALL", runas) or runas in [x.strip() for x in r.runas.split(",")]
        if who_ok and run_ok and command_matches(r.command, command):
            hit = r
    return (True, hit.nopasswd) if hit else (False, False)


def audit(text):
    """(行の番号, コード) のリスト。"""
    out = []
    for r in parse(text):
        path = r.command.split()[0]
        base = path.rsplit("/", 1)[-1]
        if r.command == "ALL":
            out.append((r.line, "nopasswd-all" if r.nopasswd else "all-commands"))
            continue
        if not path.startswith("/") and path != "sudoedit":
            out.append((r.line, "relative-path"))
        if base in ESCAPES:
            out.append((r.line, "shell-escape"))
        if "*" in r.command.partition(" ")[2]:
            out.append((r.line, "wildcard-args"))
        if path.startswith(WRITABLE):
            out.append((r.line, "writable-path"))
    return sorted(set(out))


def render(roles):
    """{'data': ['/usr/bin/systemctl restart nightly.service', ...]} から、役割ごとの決まりを作る。"""
    lines = ["# 役割ごとの sudo の決まり（visudo -cf で確かめてから置く）"]
    for role, cmds in roles.items():
        alias = re.sub(r"\W", "_", role.upper()) + "_CMDS"
        lines.append(f"Cmnd_Alias {alias} = " + ", ".join(cmds))
        lines.append(f"%{role} ALL=(root) {alias}")
    return "\n".join(lines) + "\n"
