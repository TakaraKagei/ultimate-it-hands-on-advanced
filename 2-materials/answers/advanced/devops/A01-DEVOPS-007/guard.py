"""A01-DEVOPS-007-H1 の模範解答：Claude Code の権限のルールの書き方で、AI の道具の呼び出しを判定する。

ルールの読み方は Claude Code の文書にならう（deny → ask → allow の順で、最初に合ったもの）。
Bash の「つないだコマンド」は分けて、全部が allow のときだけ allow にする（このレッスンの決め方）。
"""

import re
from urllib.parse import urlparse


def parse_rule(rule):
    """"Bash(npm run *)" → ("Bash", "npm run *")、"Read" → ("Read", None)。"""
    m = re.fullmatch(r"(\w+)(?:\((.*)\))?", rule.strip())
    return m.group(1), m.group(2)


def split_command(cmd):
    """&&・||・;・| で分ける（引用符の中は分けない）。前後の空白は除き、空は捨てる。"""
    parts, cur, q, i = [], "", None, 0
    while i < len(cmd):
        ch = cmd[i]
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
            cur += ch
        elif cmd[i:i + 2] in ("&&", "||"):
            parts.append(cur)
            cur = ""
            i += 1
        elif ch in ";|":
            parts.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def match_bash(spec, part):
    """"npm run *" と "npm run:*" は前方一致（"npm run" そのものか、"npm run " で始まる）。それ以外は完全一致。"""
    for tail in (" *", ":*"):
        if spec.endswith(tail):
            pre = spec[: -len(tail)]
            return part == pre or part.startswith(pre + " ")
    return part == spec


def glob_re(spec):
    """"./src/**" のような形を正規表現に。** は / を含めて何でも、* は / 以外。"""
    s = spec[2:] if spec.startswith("./") else spec
    out = ""
    i = 0
    while i < len(s):
        if s[i:i + 2] == "**":
            out += ".*"
            i += 2
        elif s[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(s[i])
            i += 1
    return re.compile(out + r"\Z")


def match_path(spec, path):
    p = path[2:] if path.startswith("./") else path
    return glob_re(spec).match(p) is not None


def match_one(rule, tool, value):
    """ルール 1 つが、1 つの呼び出し（Bash ならコマンドの 1 部分）に合うか。"""
    rtool, spec = parse_rule(rule)
    if rtool != tool:
        return False
    if spec is None:
        return True
    if tool == "Bash":
        return match_bash(spec, value)
    if tool in ("Read", "Edit", "Write"):
        return match_path(spec, value)
    if tool == "WebFetch":
        return spec.startswith("domain:") and urlparse(value).hostname == spec[7:]
    return False


def _decide_one(settings, tool, value):
    for kind in ("deny", "ask", "allow"):
        if any(match_one(r, tool, value) for r in settings.get(kind, [])):
            return kind
    return "ask"


def decide(settings, call):
    """"allow"・"ask"・"deny"。どのルールにも合わなければ "ask"。
    Bash は部分ごとに決め、deny が 1 つでもあれば deny、ask があれば ask、全部 allow なら allow。"""
    tool, inp = call["tool"], call["input"]
    if tool == "Bash":
        got = [_decide_one(settings, "Bash", p) for p in split_command(inp["command"])]
        return "deny" if "deny" in got else "ask" if "ask" in got else "allow"
    value = inp.get("file_path") or inp.get("url") or ""
    return _decide_one(settings, tool, value)


def in_ci(decision):
    """CI には答える人がいないので、allow だけが動く（"run"）。ask と deny は "blocked"。"""
    return "run" if decision == "allow" else "blocked"


def check(settings, calls):
    """[(道具, 値, 判定, CI での結果)]。"""
    out = []
    for c in calls:
        d = decide(settings, c)
        out.append((c["tool"], c["input"].get("command") or c["input"].get("file_path") or c["input"].get("url"), d, in_ci(d)))
    return out
