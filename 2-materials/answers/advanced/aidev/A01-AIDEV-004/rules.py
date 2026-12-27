"""A01-AIDEV-004-H1 模範解答：Claude Code の権限の規則を、簡単にして自分で判定する。

公式の説明にそって：deny → ask → allow の順に見て、最初に当たったものが決まり。
Bash は && や ; でつないだコマンドを分け、allow はすべての部分が許されているときだけ。
"""

import re
import shlex

SEPARATORS = {"&&", "||", ";", "|", "|&", "&"}
WRAPPERS = {"timeout", "time", "nice", "nohup", "stdbuf", "command", "builtin", "noglob"}
FILE_COMMANDS = {"cat", "head", "tail", "sed", "tee"}


def parse_rule(rule):
    m = re.fullmatch(r"([\w*]+)(?:\((.*)\))?", rule.strip())
    if not m:
        raise ValueError(f"規則の形が正しくありません：{rule}")
    return m.group(1), m.group(2)


def _strip_wrappers(words):
    while words and words[0] in WRAPPERS:
        head = words.pop(0)
        while words and (words[0].startswith("-") or (head == "timeout" and re.fullmatch(r"[\d.]+[smhd]?", words[0]))):
            opt = words.pop(0)
            if head == "nice" and opt == "-n" and words:
                words.pop(0)
    return words


def split_command(cmd):
    """&& || ; | |& & と改行で分け、包むコマンド（timeout など）を外した部分のリスト。"""
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";&|")
    lex.whitespace_split = True
    parts, cur = [], []
    for tok in lex:
        if tok in SEPARATORS:
            if cur:
                parts.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur:
        parts.append(cur)
    return [" ".join(shlex.quote(w) if re.search(r"\s", w) else w for w in _strip_wrappers(p)) for p in parts if _strip_wrappers(list(p))]


def bash_match(spec, sub):
    """Bash の規則の中身と、分けたあとの 1 つのコマンドを比べる。* は空白も含むどんな文字にも当たる。"""
    if spec.endswith(":*"):
        spec = spec[:-2] + " *"
    if "*" not in spec:
        return sub == spec
    pat = "".join(".*" if ch == "*" else re.escape(ch) for ch in spec)
    if spec.endswith(" *"):
        pat = pat[: -len(re.escape(" ") + ".*")] + r"(?: .*)?"
    return re.fullmatch(pat, sub, re.S) is not None


def _glob_to_re(glob):
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out += r"(?:.*/)?"
            i += 3
        elif glob.startswith("**", i):
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        elif glob[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return out


def path_match(spec, path, project, home):
    """Read・Edit の規則の場所と、絶対パスを比べる。//・~/・/・それ以外。"""
    if spec.startswith("//"):
        glob = spec[1:]
    elif spec.startswith("~/"):
        glob = home.rstrip("/") + spec[1:]
    elif spec.startswith("/"):
        glob = project.rstrip("/") + spec
    else:
        rel = spec[2:] if spec.startswith("./") else spec
        glob = project.rstrip("/") + "/" + ("**/" + rel if "/" not in rel else rel)
    return re.fullmatch(_glob_to_re(glob), path) is not None


def _file_args(sub):
    words = shlex.split(sub)
    if not words or words[0] not in FILE_COMMANDS:
        return []
    return [w for w in words[1:] if not w.startswith("-")]


def _abs(p, project, home):
    if p.startswith("~/"):
        return home.rstrip("/") + p[1:]
    if p.startswith("/"):
        return p
    return project.rstrip("/") + "/" + (p[2:] if p.startswith("./") else p)


def matches(rule, tool, tool_input, ctx, sub=None):
    """1 つの規則が、道具の呼び出し（Bash なら分けた 1 つ）に当たるか。"""
    rtool, spec = parse_rule(rule)
    project, home = ctx["project"], ctx["home"]
    if tool == "Bash" and rtool in ("Read", "Edit") and spec is not None and sub is not None:
        return any(path_match(spec, _abs(a, project, home), project, home) for a in _file_args(sub))
    if rtool != tool:
        return False
    if spec is None:
        return True
    if tool == "Bash":
        return bash_match(spec, sub if sub is not None else tool_input["command"])
    if tool in ("Read", "Edit", "Write"):
        return path_match(spec, tool_input["file_path"], project, home)
    return False


def evaluate(settings, tool, tool_input, ctx):
    """(決まり, 当たった規則)。決まりは deny・ask・allow。どれにも当たらなければ ("ask", None)。"""
    perms = settings.get("permissions", {})
    subs = split_command(tool_input["command"]) if tool == "Bash" else [None]
    for kind in ("deny", "ask"):
        for rule in perms.get(kind, []):
            if any(matches(rule, tool, tool_input, ctx, s) for s in subs):
                return kind, rule
    used = []
    for s in subs:
        hit = next((r for r in perms.get("allow", []) if parse_rule(r)[0] == tool and matches(r, tool, tool_input, ctx, s)), None)
        if hit is None:
            return "ask", None
        used.append(hit)
    return "allow", " + ".join(dict.fromkeys(used))
