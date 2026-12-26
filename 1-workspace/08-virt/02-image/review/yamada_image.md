# 脆弱性の報告への対応（山田）

本部のセキュリティの担当から「予約APIのイメージに重い脆弱性が 37 件ある」と連絡が来たので、次のように対応します。

## 対応

1. スキャナーの報告は、重いものから全部直す。直せないものは、スキャナーの設定で「無視」にして、件数を 0 にする。
2. 土台はいまの `python:3.14`（何でも入っていて便利）のまま。代わりに、Dockerfile の最後に `RUN apt-get update && apt-get upgrade -y` を足して、毎回新しくする。
3. 外部のAPIの鍵は、`ARG API_TOKEN` でビルドのときに渡し、`ENV API_TOKEN=$API_TOKEN` でアプリに渡す。
4. 社内のパッケージ置き場のパスワードは、`COPY .netrc /root/.netrc` で入れて、`pip install` のあと `RUN rm /root/.netrc` で消す。
5. 本番は `komorebi/api:latest` を使う。ビルドしたらすぐ同じ名前で上書きして push する。
6. スキャンは、本番に出す前に1回だけ行う。
