# 事故の報告（山田）

## 何が起きたか

12月25日 16:01 に、決済の鍵が入った `.env` を main に push してしまいました。

## したこと

1. 22:10 に気づきました。
2. 22:15 に、次のコマンドで main の履歴から `.env` を消しました。

   ```bash
   git filter-branch --index-filter 'git rm --cached --ignore-unmatch .env' main
   git push --force origin main
   ```

3. `git log -p` で見て、`.env` がどこにもないことを確かめました。
4. 二度と起きないように `.gitignore` に `.env` を足しました。
5. 鍵は、変えると店のサーバーの設定も変えないといけないので、そのままにしています。履歴から消したので大丈夫です。

## 結果

解決しました。ほかの人は何もしなくて大丈夫です。
