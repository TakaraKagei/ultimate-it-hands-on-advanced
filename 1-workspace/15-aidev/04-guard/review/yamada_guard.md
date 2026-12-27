# 山田さんの案：AI のガードレール

> 本番の DB を消しかけた件の対策です。これで二度と起きません。

## 1. 規則（`.claude/settings.json`）

```json
{
  "permissions": {
    "allow": ["Bash(*)", "Read", "Edit"],
    "deny": ["Bash(psql *)", "Bash(rm -rf /)"]
  }
}
```

1. 毎回聞かれると作業が止まるので、`Bash(*)` ですべてのコマンドを許します。
2. 危ないものは `deny` に書いたので、`Bash(*)` より強いはずです。`psql` と `rm -rf /` を止めます。
3. `.env` は `.gitignore` に入っているので、AI は読みません。

## 2. Hooks（`guard.sh`）

```bash
#!/bin/bash
cmd=$(jq -r .tool_input.command)
if echo "$cmd" | grep -q "DROP TABLE"; then
  echo "止めました"
  exit 1
fi
```

4. `DROP TABLE` が入っていたら、`exit 1` で止めます。
5. 大文字の `DROP TABLE` だけを見ます。SQL はふつう大文字で書くからです。
6. `jq` が入っていない人の環境では動きませんが、そのときは素通りするので作業は止まりません。

## 3. そのほか

7. サンドボックスは、コマンドが遅くなるので使いません。規則と Hooks があれば十分です。
8. 本番の DB の接続文字列は、みんなが使えるように `.env.example` に書いておきます。
9. 止められたときに AI が別の方法を探すと困るので、理由は伝えずに止めます。
