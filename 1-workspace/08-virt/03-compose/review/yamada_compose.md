# 本番の Compose の計画（山田）

開発で使っている `compose.yaml` を、本番でもほぼそのまま使います。

## 計画

1. 本番用に `compose.yaml` をコピーして `compose-prod.yaml` を作り、違うところだけ手で書きかえる。開発用も同じようにコピーで管理する。
2. DB のパスワードは、`compose-prod.yaml` の `environment` に直接書く（`POSTGRES_PASSWORD: Komorebi2026!`）。リポジトリは社内だけなので問題ない。
3. API は `depends_on: [db]` にしてあるので、DB が先に起動して、API はつながる。
4. 混む日に備えて、`docker compose up --scale api=4` で API を4台にする。ポートは今までどおり `"8000:8000"`。
5. 4台のどれに届くかは Docker が均等に振り分けるので、ロードバランサはいらない。
6. 開発用の `debug` プロファイルの `mail` サービスは、本番では使わないので、そのまま入れておいて問題ない。
7. 設定を変えたら `docker compose down && docker compose up -d` で入れかえる。DB のデータは名前つきボリュームなので消えない。
