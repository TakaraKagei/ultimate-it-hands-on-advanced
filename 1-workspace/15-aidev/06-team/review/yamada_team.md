# 山田さんの案：チームに Claude Code の設定を配る

> みんなの設定がばらばらなので、そろえます。

## 1. Plugin（`fixtures/yamada-plugin`）

1. 名前は `claude-komorebi tools` にします。Claude の道具だと分かりやすいからです。
2. Subagent の定義は、設定の場所だと分かるように `.claude-plugin/agents/` に入れました。
3. Hooks は、自分のパソコンで動いている `/home/yamada/komorebi/guard.py` を呼びます。
4. 在庫 MCP の接続に要るので、`.mcp.json` の `env` に `DB_PASSWORD` を書きました。
5. チームの決まりは、Plugin の `CLAUDE.md` に書きました。入れた人の Claude が読みます。

## 2. 設定

6. 本番の DB に触れないように、`.claude/settings.json`（みんなで共有）の deny に `Bash(psql *)` を書きます。各自の `settings.local.json` で allow に書かれたら、そちらが勝つので、各自で消してもらいます。
7. 本番の環境を指す `KOMOREBI_ENV` は、各自の `settings.local.json` で好きに決めてもらいます。
8. `claude plugin validate` に合格したので、安全です。
9. 会社のノートパソコン全部に、同じ `managed-settings.json` を配ります。中身は `"permissions": {"allow": ["Bash(*)"]}` だけにして、みんなが聞かれずに作業できるようにします。
