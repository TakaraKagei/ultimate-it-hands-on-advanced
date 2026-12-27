"""A01-AIDEV-006-H2 のチェック内容。"""

import json
import shutil
import tempfile
from pathlib import Path

from helpers import TARGET, load

ASSETS = TARGET / "fixtures" / "assets"


def _build():
    bp = load("build_plugin")
    tmp = Path(tempfile.mkdtemp())
    plugin = bp.build(ASSETS, tmp / "plugins", "komorebi-team", "0.1.0", "チームの道具", "開発チーム")
    return bp, tmp, plugin


def test_1_名前():
    bp = load("build_plugin")
    assert bp.check_name("komorebi-team") == []
    assert bp.check_name("komorebi team") and bp.check_name("Komorebi") and bp.check_name("claude-tools")
    assert bp.check_name("anthropic") and bp.check_name("cc-plugin-x")


def test_2_Pluginの形():
    bp, tmp, p = _build()
    try:
        m = json.loads((p / ".claude-plugin" / "plugin.json").read_text())
        assert m["name"] == "komorebi-team" and m["version"] == "0.1.0" and m["author"]["name"]
        assert (p / "agents" / "release-checker.md").exists() and (p / "skills" / "incident-report" / "SKILL.md").exists()
        assert not any(x.is_dir() for x in (p / ".claude-plugin").iterdir())
        cmd = json.loads((p / "hooks" / "hooks.json").read_text())["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        assert '"${CLAUDE_PLUGIN_ROOT}"' in cmd and cmd.endswith("/hooks/guard.py")
        mcp = json.loads((p / ".mcp.json").read_text())["mcpServers"]["komorebi-stock"]
        assert mcp["args"] == ["${CLAUDE_PLUGIN_ROOT}/mcp/stock_server.py"]
        assert (p / "hooks" / "guard.py").exists() and (p / "mcp" / "stock_server.py").exists()
    finally:
        shutil.rmtree(tmp)


def test_3_マーケットプレイス():
    bp, tmp, p = _build()
    try:
        d = bp.marketplace(tmp, "komorebi-tools", "開発チーム", ["komorebi-team"], "共有の Plugin")
        f = json.loads((tmp / ".claude-plugin" / "marketplace.json").read_text())
        assert f == d and f["name"] == "komorebi-tools" and f["owner"]["name"]
        assert f["plugins"] == [{"name": "komorebi-team", "source": "./plugins/komorebi-team", "description": "チームの道具"}]
    finally:
        shutil.rmtree(tmp)


def test_4_自分のPluginは合格():
    bp, tmp, p = _build()
    try:
        assert [x for x in bp.validate(p) if x[0] == "error"] == []
    finally:
        shutil.rmtree(tmp)


def test_5_山田さんのPluginの問題を見つける():
    bp = load("build_plugin")
    codes = {c for _, c, _ in bp.validate(TARGET / "fixtures" / "yamada-plugin")}
    assert {"bad-name", "component-in-manifest-dir", "absolute-path", "secret-in-mcp-env", "claude-md"} <= codes


def test_6_秘密は環境変数の参照ならよい():
    bp, tmp, p = _build()
    try:
        mf = p / ".mcp.json"
        d = json.loads(mf.read_text())
        d["mcpServers"]["komorebi-stock"]["env"] = {"DB_PASSWORD": "${KOMOREBI_DB_PASSWORD}"}
        mf.write_text(json.dumps(d))
        assert not [x for x in bp.validate(p) if x[1] == "secret-in-mcp-env"]
        d["mcpServers"]["komorebi-stock"]["env"] = {"API_KEY": "abc123"}
        mf.write_text(json.dumps(d))
        assert [x for x in bp.validate(p) if x[1] == "secret-in-mcp-env"]
    finally:
        shutil.rmtree(tmp)
