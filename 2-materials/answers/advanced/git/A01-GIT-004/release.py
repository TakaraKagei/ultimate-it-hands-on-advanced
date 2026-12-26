"""コミットのメッセージから、次の版の番号とリリースノートを作る（A01-GIT-004-H2 の模範解答）。"""

import re
import subprocess

HEAD_RE = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^()\s]+)\))?(?P<bang>!)?: (?P<subject>\S.*)$")
SECTIONS = [("breaking", "互換性のない変更"), ("feat", "新しい機能"), ("fix", "直したこと")]


def parse_message(msg):
    """Conventional Commits の形なら {type, scope, breaking, subject}、そうでなければ None。"""
    lines = msg.strip().splitlines()
    if not lines:
        return None
    m = HEAD_RE.match(lines[0])
    if not m:
        return None
    breaking = bool(m["bang"]) or any(re.match(r"^BREAKING[ -]CHANGE: ", x) for x in lines[1:])
    return {"type": m["type"], "scope": m["scope"], "breaking": breaking, "subject": m["subject"]}


def next_version(current, messages):
    """current（"v1.2.3" か "1.2.3"）から、messages で決まる次の版（"v" つき）。上がらなければ None。"""
    major, minor, patch = (int(x) for x in current.lstrip("v").split("."))
    parsed = [p for p in map(parse_message, messages) if p]
    if any(p["breaking"] for p in parsed):
        return f"v{major + 1}.0.0"
    if any(p["type"] == "feat" for p in parsed):
        return f"v{major}.{minor + 1}.0"
    if any(p["type"] == "fix" for p in parsed):
        return f"v{major}.{minor}.{patch + 1}"
    return None


def release_notes(version, commits):
    """commits は [(ID, メッセージ)]（古い順）。分類ごとに、古い順に並べた Markdown。"""
    groups = {k: [] for k, _ in SECTIONS}
    skipped = 0
    for sha, msg in commits:
        p = parse_message(msg)
        if not p:
            skipped += 1
            continue
        key = "breaking" if p["breaking"] else p["type"]
        if key in groups:
            scope = f"**{p['scope']}**：" if p["scope"] else ""
            groups[key].append(f"- {scope}{p['subject']}（`{sha[:7]}`）")
    out = [f"## {version}", ""]
    for key, title in SECTIONS:
        if groups[key]:
            out += [f"### {title}", "", *groups[key], ""]
    if skipped:
        out += [f"形の決まりに合わないコミットが {skipped} 個あり、ノートに入れていません。", ""]
    return "\n".join(out)


def latest_tag(repo):
    r = subprocess.run(["git", "-C", str(repo), "describe", "--tags", "--abbrev=0", "--match", "v*"],
                       capture_output=True, text=True)
    return r.stdout.strip() or None


def collect(repo, since):
    """since（タグ）から HEAD までの main のコミット [(ID, メッセージ)] を古い順に。"""
    rng = f"{since}..HEAD" if since else "HEAD"
    out = subprocess.run(["git", "-C", str(repo), "log", "--reverse", "--first-parent", "--format=%H%x00%B%x1e", rng],
                         capture_output=True, text=True, check=True).stdout
    return [tuple(x.strip("\n").split("\0", 1)) for x in out.split("\x1e") if x.strip()]
