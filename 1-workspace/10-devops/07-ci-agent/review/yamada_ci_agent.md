# CI で Claude Code を動かす案（山田）

1. PR のコメントに `@claude` と書けば、誰でも（フォークから PR を出した外の人も）AI のレビューを動かせるようにします。
2. 止まると困るので、`--allowedTools "Bash,Read,Edit,WebFetch"` で全部の道具を許します。
3. 危ないのは curl と .env だけなので、deny に `Bash(curl *)` と `Read(./.env)` を書けば十分です。
4. CI の環境変数には、本番の DB のパスワードと、write-all の GITHUB_TOKEN をそのまま置きます（AI が使うかもしれないので）。
5. プロンプトには、PR の本文とコメントを、そのまま貼りつけます。
6. 結果の JSON は、subtype が "success" なら成功とします。費用は見ません。
