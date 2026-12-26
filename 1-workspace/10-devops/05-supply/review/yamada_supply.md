# 依存とリリースの守り方の案（山田）

1. 社内のパッケージ（komorebi-utils）は社内の置き場に置き、`pip install --extra-index-url <社内の置き場> -r requirements.txt` で入れます。
2. requirements.txt には名前だけを書き、版は固定しません（いつも最新が入って安全）。
3. ライセンスは、PyPI のページで「OSI Approved」と書いてあれば、問題ないとします。
4. リリースの tar.gz は、山田の手元の PC でビルドして、署名して置きます（CI より速いので）。
5. 来歴（provenance）の署名が正しければ、中身も正しいとみなして、ダウンロードした tar.gz のハッシュは確かめません。
6. 部品の一覧（SBOM）は、監査のときに手で作ります。
