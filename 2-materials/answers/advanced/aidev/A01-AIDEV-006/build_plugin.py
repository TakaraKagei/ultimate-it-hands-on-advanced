"""A01-AIDEV-006-H2 模範解答：チームの道具を 1 つの Plugin にまとめ、マーケットプレイスに載せ、チームの決まりで確かめる。"""

import json
import re
import shutil
from pathlib import Path

ROOT_VAR = "${CLAUDE_PLUGIN_ROOT}"
RESERVED_PREFIX = ("claude-", "anthropic-", "anthropics-", "cc-plugin-")
RESERVED = {"claude", "anthropic", "anthropics", "claude-code", "claude-mods"}
SECRET_KEY = re.compile(r"(PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE)", re.I)


def check_name(name):
    """名前の誤りのリスト（空なら良い）。"""
    errs = []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or ""):
        errs.append("名前は小文字・数字・ハイフンの kebab-case にしてください")
    if name in RESERVED or (name or "").startswith(RESERVED_PREFIX):
        errs.append("claude- などで始まる名前は、Anthropic のものと紛れるので使えません")
    return errs


def build(assets, out, name, version, description, author):
    """assets（agents・skills・hooks/guard.py・mcp/stock_server.py）から Plugin を作り、そのフォルダを返す。"""
    if check_name(name):
        raise ValueError(check_name(name)[0])
    assets, plugin = Path(assets), Path(out) / name
    shutil.rmtree(plugin, ignore_errors=True)
    (plugin / ".claude-plugin").mkdir(parents=True)
    for d in ("agents", "skills", "hooks", "mcp"):
        if (assets / d).exists():
            shutil.copytree(assets / d, plugin / d, ignore=shutil.ignore_patterns("__pycache__"))
    manifest = {"name": name, "version": version, "description": description, "author": {"name": author}, "license": "MIT"}
    (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    hooks = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": f'python3 "{ROOT_VAR}"/hooks/guard.py'}]}]}}
    (plugin / "hooks" / "hooks.json").write_text(json.dumps(hooks, indent=2) + "\n")
    mcp = {"mcpServers": {"komorebi-stock": {"command": "python3", "args": [f"{ROOT_VAR}/mcp/stock_server.py"]}}}
    (plugin / ".mcp.json").write_text(json.dumps(mcp, indent=2) + "\n")
    (plugin / "README.md").write_text(f"# {name}\n\n{description}\n")
    return plugin


def marketplace(root, name, owner, plugins, description=""):
    """root/.claude-plugin/marketplace.json を書く。plugins は root/plugins/ の下のフォルダ名のリスト。"""
    root = Path(root)
    entries = []
    for p in plugins:
        m = json.loads((root / "plugins" / p / ".claude-plugin" / "plugin.json").read_text())
        entries.append({"name": m["name"], "source": f"./plugins/{p}", "description": m.get("description", "")})
    data = {"name": name, "owner": {"name": owner}, "description": description, "plugins": entries}
    for p in plugins:   # README に、入れ方の 1 行を書く
        readme = root / "plugins" / p / "README.md"
        line = f"\n## 入れ方\n\n```bash\nclaude plugin install {p}@{name}\n```\n"
        if readme.exists() and "plugin install" not in readme.read_text():
            readme.write_text(readme.read_text() + line)
    (root / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (root / ".claude-plugin" / "marketplace.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return data


def _commands(plugin):
    f = plugin / "hooks" / "hooks.json"
    if not f.exists():
        return []
    data = json.loads(f.read_text())
    return [h.get("command", "") for groups in data.get("hooks", {}).values() for g in groups for h in g.get("hooks", [])]


def validate(plugin):
    """チームの決まりで確かめる。[(level, code, message)]。level は error か warning。"""
    plugin, out = Path(plugin), []
    mf = plugin / ".claude-plugin" / "plugin.json"
    if not mf.exists():
        return [("error", "no-manifest", "チームの Plugin には .claude-plugin/plugin.json を置いてください")]
    m = json.loads(mf.read_text())
    for e in check_name(m.get("name", "")):
        out.append(("error", "bad-name", e))
    for k in ("version", "description", "author"):
        if not m.get(k):
            out.append(("warning", f"no-{k}", f"{k} がありません"))
    for d in sorted(p.name for p in (plugin / ".claude-plugin").iterdir() if p.is_dir()):
        out.append(("error", "component-in-manifest-dir", f".claude-plugin/{d} は読みこまれません。Plugin の一番上に置いてください"))
    for cmd in _commands(plugin):
        rest = re.sub(r'"?\$\{CLAUDE_PLUGIN_ROOT\}"?(/[\w.\-/]*)?', " ", cmd)
        paths = re.findall(r"(?<![\w.])(/[\w.\-]+(?:/[\w.\-]+)+)", rest)
        if paths:
            out.append(("error", "absolute-path", f"Hooks のコマンドに絶対パス {paths[0]} があります。{ROOT_VAR} を使ってください"))
        if ROOT_VAR in cmd and f'"{ROOT_VAR}"' not in cmd and f'"{ROOT_VAR}/' not in cmd:
            out.append(("warning", "unquoted-root", f"{ROOT_VAR} を \" で囲んでください（空白を含む場所で壊れます）"))
    mcp = plugin / ".mcp.json"
    if mcp.exists():
        for sname, conf in json.loads(mcp.read_text()).get("mcpServers", {}).items():
            for k, v in (conf.get("env") or {}).items():
                if SECRET_KEY.search(k) and not re.fullmatch(r"\$\{[A-Z0-9_]+\}", str(v)):
                    out.append(("error", "secret-in-mcp-env", f"{sname} の env の {k} に値が書いてあります。秘密は Plugin に入れないでください"))
    if (plugin / "CLAUDE.md").exists():
        out.append(("warning", "claude-md", "Plugin の CLAUDE.md は読みこまれません。skills にしてください"))
    return out
